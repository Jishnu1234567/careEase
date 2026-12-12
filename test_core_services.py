import os
import secrets
import unittest
from unittest.mock import patch
from datetime import date, datetime, time, timedelta
from decimal import Decimal

os.environ.setdefault("SECRET_KEY", secrets.token_urlsafe(32))
os.environ.setdefault("DB_USER", "test")
os.environ.setdefault("DB_PASSWORD", "test")
os.environ.setdefault("DB_HOST", "127.0.0.1")
os.environ.setdefault("DB_NAME", "test")
os.environ["AI_EXTERNAL_PROCESSING_ENABLED"] = "false"

import app.models
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database.base import Base
from app.main import app
from app.core.security import verify_password
from app.models.appointment import Appointment
from app.models.department import Department
from app.models.doctor import Doctor
from app.models.doctor_schedule import DoctorSchedule
from app.models.patient import Patient
from app.models.queue_token import QueueToken
from app.models.knowledge_chunk import KnowledgeChunk
from app.models.user import User
from app.services.appointment_service import (
    cancel_appointment,
    create_appointment,
    get_available_slots,
    reschedule_appointment,
)
from app.services.auth_service import change_user_password
from app.services.assistant_service import answer_hospital_question, check_symptoms
from app.services.dashboard_service import (
    get_doctor_dashboard,
    get_operations_dashboard,
    get_patient_dashboard,
)
from app.services.doctor_schedule_service import (
    create_doctor_schedule,
    update_doctor_schedule,
    update_doctor_schedule_status,
)
from app.services.patient_service import search_patients, update_patient_fields
from app.services.knowledge_service import (
    create_knowledge_chunks,
    retrieve_relevant_chunks,
    update_knowledge_chunk_status,
)
from app.services.gemini_service import embed_text, generate_grounded_answer
from app.services.notification_service import send_email_notification
from app.services.queue_service import (
    call_next_patient,
    get_queue_position,
    issue_queue_token,
    update_queue_status,
)
from app.services.report_service import (
    get_department_doctor_statistics,
    get_doctor_workload,
    get_reporting_summary,
)
from app.services.user_service import create_staff_user, update_user_status


class CareEaseCoreServiceTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine, expire_on_commit=False)

        department = Department(name="Test Department")
        doctor_user = User(
            full_name="Test Doctor", email="doctor@test.invalid",
            password_hash="test-hash", role="doctor",
        )
        patient_user = User(
            full_name="Test Patient", email="patient@test.invalid",
            phone="1234567890", password_hash="test-hash", role="patient",
        )
        self.db.add_all([department, doctor_user, patient_user])
        self.db.flush()

        self.department = department
        self.doctor = Doctor(
            user_id=doctor_user.id, department_id=department.id,
            qualification="MD", consultation_fee=Decimal("0.00"), is_active=True,
        )
        self.patient = Patient(user_id=patient_user.id)
        self.admin = User(
            full_name="Test Administrator", email="admin@test.invalid",
            password_hash="test-hash", role="admin", is_active=True,
        )
        self.db.add_all([self.doctor, self.patient, self.admin])
        self.db.commit()
        self.db.refresh(self.doctor)
        self.db.refresh(self.patient)
        self.db.refresh(self.admin)

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    @staticmethod
    def next_monday():
        today = date.today()
        return today + timedelta(days=(7 - today.weekday()) % 7 or 7)

    def test_schedule_overlap_and_upcoming_appointment_protection(self):
        schedule = create_doctor_schedule(self.db, self.doctor.id, {
            "day_of_week": 0, "start_time": time(9), "end_time": time(13),
            "slot_duration_minutes": 20,
        })
        self.db.add(Appointment(
            patient_id=self.patient.id, doctor_id=self.doctor.id,
            appointment_date=self.next_monday(), start_time=time(9, 20),
            end_time=time(9, 40), status="pending",
        ))
        self.db.commit()
        with self.assertRaisesRegex(ValueError, "overlaps"):
            create_doctor_schedule(self.db, self.doctor.id, {
                "day_of_week": 0, "start_time": time(12), "end_time": time(14),
                "slot_duration_minutes": 20,
            })
        with self.assertRaisesRegex(ValueError, "invalidate"):
            update_doctor_schedule_status(self.db, schedule.id, False)
        changed = update_doctor_schedule(self.db, schedule.id, {"end_time": time(12)})
        self.assertEqual(changed.end_time, time(12))

    def test_appointment_booking_rescheduling_and_cancellation(self):
        appointment_date = self.next_monday()
        self.db.add(DoctorSchedule(
            doctor_id=self.doctor.id, day_of_week=0,
            start_time=time(9), end_time=time(10),
            slot_duration_minutes=20, is_active=True,
        ))
        self.db.commit()
        self.assertEqual(len(get_available_slots(self.db, self.doctor.id, appointment_date)), 3)
        appointment = create_appointment(
            self.db, self.patient.id, self.doctor.id, appointment_date, time(9), "Checkup"
        )
        with self.assertRaisesRegex(ValueError, "already booked"):
            create_appointment(self.db, self.patient.id, self.doctor.id, appointment_date, time(9))
        moved = reschedule_appointment(self.db, appointment.id, appointment_date, time(9, 20))
        self.assertEqual(moved.start_time, time(9, 20))
        cancel_appointment(self.db, appointment.id, "Test cancellation")
        slots = get_available_slots(self.db, self.doctor.id, appointment_date)
        self.assertIn(time(9, 20), [slot["start_time"] for slot in slots])
        with self.assertRaisesRegex(ValueError, "past"):
            create_appointment(
                self.db, self.patient.id, self.doctor.id,
                date.today() - timedelta(days=1), time(9),
            )

    def test_queue_issue_call_position_completion_and_cancellation_sync(self):
        today = date.today()
        appointments = [
            Appointment(
                patient_id=self.patient.id, doctor_id=self.doctor.id,
                appointment_date=today, start_time=time(9, index * 20),
                end_time=time(9, index * 20 + 20), status="confirmed",
            )
            for index in range(2)
        ]
        self.db.add_all(appointments)
        self.db.add(DoctorSchedule(
            doctor_id=self.doctor.id, day_of_week=today.weekday(),
            start_time=time(0), end_time=time(23, 59),
            slot_duration_minutes=20, is_active=True,
        ))
        self.db.commit()
        first = issue_queue_token(self.db, appointments[0].id)
        self.assertEqual(issue_queue_token(self.db, appointments[0].id).id, first.id)
        second = issue_queue_token(self.db, appointments[1].id)
        self.assertEqual((first.token_number, second.token_number), (1, 2))
        self.assertEqual(call_next_patient(self.db, self.doctor.id, today).id, first.id)
        position = get_queue_position(self.db, second.id)
        self.assertEqual((position["people_ahead"], position["estimated_wait_minutes"]), (1, 20))
        update_queue_status(self.db, first.id, "in_consultation")
        update_queue_status(self.db, first.id, "completed")
        self.assertEqual(self.db.get(Appointment, appointments[0].id).status, "completed")
        cancel_appointment(self.db, appointments[1].id, "No longer needed")
        self.assertEqual(self.db.get(QueueToken, second.id).status, "cancelled")

    def test_patient_profile_update_and_staff_search(self):
        update_patient_fields(self.db, self.patient.id, {"gender": "Other", "address": "Test"})
        update_patient_fields(self.db, self.patient.id, {"gender": None})
        self.assertIsNone(self.db.get(Patient, self.patient.id).gender)
        self.assertEqual(len(search_patients(self.db, "Test Patient")), 1)

    def test_staff_password_hashing_and_last_admin_protection(self):
        staff = create_staff_user(self.db, {
            "full_name": "Second Administrator", "email": "admin2@test.invalid",
            "phone": None, "password": "test-only-strong-password", "role": "admin",
        })
        self.assertNotEqual(staff.password_hash, "test-only-strong-password")
        self.assertTrue(verify_password("test-only-strong-password", staff.password_hash))
        update_user_status(self.db, self.admin.id, False)
        with self.assertRaisesRegex(ValueError, "last active administrator"):
            update_user_status(self.db, staff.id, False)

    def test_user_password_change_verifies_old_password_and_rehashes(self):
        account = create_staff_user(self.db, {
            "full_name": "Password Test User", "email": "password@test.invalid",
            "phone": None, "password": "old-strong-test-password", "role": "receptionist",
        })
        change_user_password(self.db, account, "old-strong-test-password", "new-strong-test-password")
        self.assertTrue(verify_password("new-strong-test-password", account.password_hash))
        with self.assertRaisesRegex(ValueError, "Current password is incorrect"):
            change_user_password(self.db, account, "wrong-current-password", "another-new-test-password")

    def test_openapi_routes_and_management_security(self):
        spec = app.openapi()
        self.assertIn("/api/v1/appointments", spec["paths"])
        self.assertIn("/api/v1/queue/doctors/{doctor_id}/call-next", spec["paths"])
        self.assertIn("/api/v1/dashboard/operations", spec["paths"])
        self.assertIn("/api/v1/assistant/chat", spec["paths"])
        self.assertIn("/api/v1/assistant/symptom-check", spec["paths"])
        self.assertIn("/api/v1/assistant/knowledge", spec["paths"])
        self.assertIn("/api/v1/auth/change-password", spec["paths"])
        self.assertTrue(spec["paths"]["/api/v1/departments/"]["post"].get("security"))
        self.assertFalse(spec["paths"]["/api/v1/departments/"]["get"].get("security"))

    def test_knowledge_retrieval_and_medical_safety_fallbacks(self):
        chunks = create_knowledge_chunks(
            self.db,
            title="Appointment guide",
            category="appointments",
            source="Reception FAQ",
            content=(
                "Patients can book an appointment by signing in, selecting an active doctor, "
                "choosing a date and available time, then submitting the booking."
            ),
        )
        self.assertEqual(len(chunks), 1)
        self.assertIsNone(chunks[0].embedding)
        results = retrieve_relevant_chunks(self.db, "How can I book an appointment?")
        self.assertEqual(results[0].title, "Appointment guide")
        self.assertEqual(retrieve_relevant_chunks(self.db, "unrelated astronomy question"), [])
        user = self.db.get(User, self.patient.user_id)
        safe = answer_hospital_question(self.db, user, "What medication should I take for a fever?")
        self.assertIn("can't diagnose", safe["answer"])
        emergency = answer_hospital_question(self.db, user, "I have chest pain")
        self.assertIn("emergency services", emergency["answer"])
        update_knowledge_chunk_status(self.db, chunks[0].id, False)
        self.assertEqual(retrieve_relevant_chunks(self.db, "book an appointment"), [])

    def test_assistant_uses_live_schedule_and_does_not_treat_generic_status_as_personal(self):
        weekday = date.today().weekday()
        self.db.add(DoctorSchedule(
            doctor_id=self.doctor.id, day_of_week=weekday,
            start_time=time(9), end_time=time(12),
            slot_duration_minutes=30, is_active=True,
        ))
        self.db.commit()
        user = self.db.get(User, self.doctor.user_id)
        answer = answer_hospital_question(self.db, user, "What are Dr Test hours?")
        self.assertIn("Published weekly schedule for Dr. Test Doctor", answer["answer"])
        patient_user = self.db.get(User, self.patient.user_id)
        generic = answer_hospital_question(self.db, patient_user, "What does appointment status mean?")
        self.assertNotIn("Your upcoming appointments:", generic["answer"])

    def test_symptom_guidance_refuses_prescribing_and_escalates_red_flags(self):
        fever = answer_hospital_question(
            self.db, self.db.get(User, self.patient.user_id),
            "What medicine should I take for a fever?",
        )
        self.assertIn("can't choose a fever medicine or dose", fever["answer"])
        self.assertIn("doctor or pharmacist", fever["answer"])
        self.assertEqual(len(fever["sources"]), 2)

        infant = check_symptoms("under_3_months", "fever", "today", 38.0)
        self.assertEqual(infant["urgency"], "urgent_medical_review")
        emergency = check_symptoms("adult_18_to_64", "difficulty breathing", "one hour")
        self.assertEqual(emergency["urgency"], "emergency_now")
        general = check_symptoms("adult_18_to_64", "mild cough", "two days")
        self.assertEqual(general["urgency"], "contact_clinician")
        self.assertIn("can't diagnose", general["message"])

    def test_external_services_are_disabled_without_explicit_configuration(self):
        with patch.dict(os.environ, {
            "AI_EXTERNAL_PROCESSING_ENABLED": "false",
            "GEMINI_API_KEY": "unused-test-value",
            "SMTP_HOST": "",
        }, clear=False):
            self.assertIsNone(embed_text("test text", "RETRIEVAL_QUERY"))
            self.assertIsNone(generate_grounded_answer("question", "context"))
            self.assertFalse(send_email_notification("test@example.invalid", "test", "test"))

    def test_dashboard_and_reporting_aggregates(self):
        now = datetime.now()
        appointment = Appointment(
            patient_id=self.patient.id, doctor_id=self.doctor.id,
            appointment_date=date.today(), start_time=time(9), end_time=time(9, 20),
            status="completed",
        )
        self.db.add(appointment)
        self.db.flush()
        self.db.add(QueueToken(
            appointment_id=appointment.id, doctor_id=self.doctor.id,
            queue_date=date.today(), token_number=1, status="completed",
            issued_at=now - timedelta(minutes=12), called_at=now - timedelta(minutes=5),
            completed_at=now,
        ))
        self.db.commit()
        report = get_reporting_summary(self.db, date.today(), date.today())
        self.assertEqual(report["total_appointments"], 1)
        self.assertEqual(report["completion_rate_percent"], 100.0)
        self.assertEqual(report["average_queue_wait_minutes"], 7.0)
        self.assertEqual(get_department_doctor_statistics(self.db)[0]["active_doctors"], 1)
        self.assertEqual(get_doctor_workload(self.db, date.today(), date.today())[0]["appointment_count"], 1)
        self.assertEqual(len(get_patient_dashboard(self.db, self.patient.id)["recent_appointments"]), 1)
        self.assertEqual(len(get_doctor_dashboard(self.db, self.doctor.id)["today_appointments"]), 1)
        self.assertEqual(get_operations_dashboard(self.db)["total_patients"], 1)


if __name__ == "__main__":
    unittest.main()
