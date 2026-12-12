import os
import re
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.department import Department
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.user import User
from app.services.appointment_service import get_available_slots
from app.services.appointment_service import get_patient_appointments
from app.services.doctor_schedule_service import get_doctor_schedules
from app.services.gemini_service import GeminiServiceError, generate_grounded_answer
from app.services.knowledge_service import retrieve_relevant_chunks
from app.services.queue_service import get_patient_daily_tokens, get_queue_position


EMERGENCY_PATTERN = re.compile(
    r"can't breathe|cannot breathe|difficulty breathing|shortness of breath|"
    r"severe bleeding|heavy bleeding|chest pain|unconscious|overdose|poisoned|"
    r"stroke symptoms|face droop|sudden weakness|severe allergic reaction|"
    r"suicid(?:al|e)|end my life|kill myself|seizure|having a fit|stiff neck|"
    r"hard to wake|difficult to wake|not waking|confus(?:ed|ion)|blue lips|"
    r"non[- ]blanching rash|rash that (?:does not|doesn't|won't) fade",
    re.IGNORECASE,
)
FEVER_PATTERN = re.compile(r"\bfever\b|high temperature|temperature of", re.IGNORECASE)
MEDICAL_PATTERN = re.compile(
    r"diagnos|symptom|treatment|medicine|medication|dosage|prescription|"
    r"what is wrong|what's wrong|should i take|side effect|fever|pain|rash|"
    r"cough|headache|dizz(?:y|iness)|nausea|vomit|diarrh|swelling|infection|"
    r"pregnan|allerg(?:y|ic)|blood pressure|blood sugar|injur|wound",
    re.IGNORECASE,
)

DOCTOR_STOP_WORDS = {
    "doctor", "doctors", "dr", "find", "which", "who", "with", "have",
    "specialist", "specialists", "specialty", "specialties", "available",
    "availability", "schedule", "schedules", "timing", "timings", "hours",
    "time", "when", "what", "department", "departments", "hospital",
    "today", "tomorrow", "appointment", "appointments", "book", "booking",
}


def _patient_for_user(db: Session, user_id: int):
    return db.execute(
        select(Patient).where(Patient.user_id == user_id)
    ).scalar_one_or_none()


def _live_patient_appointments(db: Session, user: User):
    patient = _patient_for_user(db, user.id)
    if patient is None:
        return "Your patient profile is not available. Please contact reception."
    items = get_patient_appointments(db, patient.id, limit=10)
    upcoming = [item for item in items if item.status in {"pending", "confirmed"}]
    if not upcoming:
        return "I found no upcoming appointments on your account."
    return "Your upcoming appointments:\n" + "\n".join(
        f"• {item.appointment_date.isoformat()} at {item.start_time.strftime('%H:%M')} — {item.status}"
        for item in upcoming
    )


def _live_patient_queue(db: Session, user: User):
    patient = _patient_for_user(db, user.id)
    if patient is None:
        return "Your patient profile is not available. Please contact reception."
    from datetime import date

    tokens = get_patient_daily_tokens(db, patient.id, date.today())
    if not tokens:
        return "There is no queue token on your account for today. Please contact reception if you have checked in."
    lines = []
    for token in tokens:
        position = get_queue_position(db, token.id)
        if position["position"] is None:
            lines.append(f"Token {token.token_number}: {token.status}.")
        else:
            lines.append(
                f"Token {token.token_number}: {token.status}, position "
                f"{position['position']}, about {position['estimated_wait_minutes']} minutes estimated."
            )
    return "\n".join(lines)


def _department_answer(db: Session):
    departments = db.execute(
        select(Department)
        .where(Department.is_active.is_(True))
        .order_by(Department.name)
    ).scalars().all()
    if not departments:
        return "No active department information is currently available. Please contact reception."
    return "Active departments: " + ", ".join(item.name for item in departments) + "."


def _matching_doctors(db: Session, question: str):
    terms = [term for term in re.findall(r"[a-zA-Z]{3,}", question.lower()) if term not in DOCTOR_STOP_WORDS]
    doctors = db.execute(
        select(Doctor)
        .options(joinedload(Doctor.user), joinedload(Doctor.department))
        .where(Doctor.is_active.is_(True))
        .order_by(Doctor.id)
    ).scalars().all()
    matches = []
    for doctor in doctors:
        name = (doctor.user.full_name or "").lower()
        specialty = (doctor.specialization or "").lower()
        department = (doctor.department.name or "").lower()
        score = sum(3 for term in terms if term in name)
        score += sum(2 for term in terms if term in specialty)
        score += sum(2 for term in terms if term in department)
        if score:
            matches.append((score, doctor))
    matches.sort(key=lambda item: (-item[0], item[1].id))
    return terms, matches


def _doctor_answer(db: Session, question: str):
    terms, matches = _matching_doctors(db, question)
    if not terms:
        return "Tell me the department or specialty you are looking for."
    if not matches:
        return "I couldn't find an active doctor matching that specialty. Try a department or specialty name, or contact reception."
    return "Matching doctors: " + "; ".join(
        f"{doctor.user.full_name} — {doctor.specialization or doctor.department.name}"
        for _, doctor in matches[:5]
    ) + "."


def _requested_date(question: str) -> date | None:
    lowered = question.lower()
    if "today" in lowered:
        return date.today()
    if "tomorrow" in lowered:
        return date.today() + timedelta(days=1)
    for value in re.findall(r"\b\d{4}-\d{2}-\d{2}\b", question):
        try:
            return date.fromisoformat(value)
        except ValueError:
            continue
    for value in re.findall(r"\b\d{1,2}/\d{1,2}/\d{4}\b", question):
        try:
            return datetime.strptime(value, "%d/%m/%Y").date()
        except ValueError:
            continue
    return None


def _doctor_schedule_answer(db: Session, question: str):
    terms, matches = _matching_doctors(db, question)
    if not terms:
        return "Tell me a doctor's name, department, or specialty so I can check the correct schedule."
    if not matches:
        return "I couldn't find an active doctor matching that name or specialty. Try the hospital directory or contact reception."
    if len(matches) > 1 and matches[0][0] == matches[1][0]:
        return "I found more than one possible doctor: " + "; ".join(
            f"{doctor.user.full_name} ({doctor.specialization or doctor.department.name})"
            for _, doctor in matches[:4]
        ) + ". Please specify which doctor."
    doctor = matches[0][1]
    requested = _requested_date(question)
    if requested:
        try:
            slots = get_available_slots(db, doctor.id, requested)
        except ValueError:
            slots = []
        if not slots:
            return f"I found no available appointment times for Dr. {doctor.user.full_name} on {requested.isoformat()}. Try another date or contact reception."
        times = ", ".join(slot["start_time"].strftime("%H:%M") for slot in slots[:10])
        more = " More times may be available in the booking page." if len(slots) > 10 else ""
        return f"Available times for Dr. {doctor.user.full_name} on {requested.isoformat()}: {times}.{more}"
    schedules = get_doctor_schedules(db, doctor.id)
    if not schedules:
        return f"I couldn't find a published weekly schedule for Dr. {doctor.user.full_name}. Please contact reception to confirm availability."
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    hours = "; ".join(
        f"{days[item.day_of_week]} {item.start_time.strftime('%H:%M')}–{item.end_time.strftime('%H:%M')}"
        for item in schedules
    )
    return f"Published weekly schedule for Dr. {doctor.user.full_name}: {hours}. Appointment slots can change; check a date in the booking page for current availability."


def _fallback_answer(chunks):
    if not chunks:
        return "I couldn't find verified hospital information for that question. Please contact hospital staff."
    return "Here is the relevant hospital information I found:\n" + "\n".join(
        f"• {chunk.content}" for chunk in chunks
    )


def _medical_guidance_answer(question: str):
    fever_question = bool(FEVER_PATTERN.search(question))
    answer = (
        "I can help you organize symptom information, but I can't identify the cause, "
        "diagnose you, or decide how urgent it is from chat. If symptoms are severe, "
        "worsening, or worrying, contact a healthcare professional. For a possible "
        "emergency—such as trouble breathing, severe chest pain, a seizure, confusion, "
        "or difficulty waking—contact local emergency services or go to an emergency department now."
    )
    sources = []
    if fever_question:
        answer = (
            "I can't choose a fever medicine or dose for you. What is safe depends on "
            "age, pregnancy, health conditions, allergies, and other medicines; ask a "
            "doctor or pharmacist for an option suitable for that person. Rest and "
            "fluids may help with comfort if the person can drink. For a baby under "
            "3 months with a temperature of 38°C or higher, seek urgent medical advice. "
            "For anyone, seek medical help if the fever is getting worse, is not improving, "
            "or you are concerned. I can help organize the symptoms and duration to share "
            "with a clinician, but I can't diagnose or assess whether it is safe to wait."
        )
        sources = [
            {"title": "NHS: High temperature (fever) in adults", "category": "medical_safety", "source": "https://www.nhs.uk/symptoms/fever-in-adults/"},
            {"title": "NHS: High temperature (fever) in children", "category": "medical_safety", "source": "https://www.nhs.uk/symptoms/fever-in-children/"},
        ]
    return {"answer": answer, "sources": sources}


def check_symptoms(age_group: str, symptoms: str, duration: str, temperature_c: float | None = None):
    """Offer conservative escalation guidance; this is not a diagnostic triage score."""
    fever = bool(FEVER_PATTERN.search(symptoms)) or temperature_c is not None
    source_list = []
    if fever:
        source_list.append({
            "title": "NHS: High temperature (fever) in adults and children",
            "category": "medical_safety",
            "source": "https://www.nhs.uk/symptoms/fever-in-children/",
        })

    if EMERGENCY_PATTERN.search(symptoms):
        return {
            "urgency": "emergency_now",
            "message": "The symptoms you entered include a possible emergency warning sign. This checker cannot assess severity. Contact local emergency services or go to the nearest emergency department now; do not wait for an AI response.",
            "next_steps": [
                "If possible, have someone stay with the person and help contact emergency care.",
                "Share the symptoms, when they started, age group, and any measured temperature with the clinician.",
            ],
            "sources": source_list,
        }

    infant_fever = (
        (age_group == "under_3_months" and temperature_c is not None and temperature_c >= 38)
        or (age_group == "3_to_6_months" and temperature_c is not None and temperature_c >= 39)
    )
    if infant_fever:
        return {
            "urgency": "urgent_medical_review",
            "message": "The age group and temperature entered match an NHS threshold for urgent medical advice. Contact a local urgent medical service or emergency department now for guidance. This tool cannot assess the cause or severity.",
            "next_steps": [
                "Tell the clinician the child's age, measured temperature, how it was measured, and when the fever began.",
                "Do not rely on this checker to decide that it is safe to wait.",
            ],
            "sources": source_list,
        }

    next_steps = [
        f"Tell a clinician what the symptoms are and when they began (duration entered: {duration}).",
        "Include age group, relevant conditions, allergies, current medicines, and any measured temperature.",
        "Contact a healthcare professional if symptoms worsen, do not improve, or concern you.",
        "Do not use this result to rule out a serious condition or delay urgent care.",
    ]
    if fever:
        next_steps.insert(0, "For comfort, rest and fluids may help if the person can drink; ask a doctor or pharmacist before choosing fever medicine.")
    return {
        "urgency": "contact_clinician",
        "message": "I can't diagnose symptoms or determine that it is safe to wait. This check only helps organize information for a clinician; it does not identify a condition or prescribe treatment.",
        "next_steps": next_steps,
        "sources": source_list,
    }


def answer_hospital_question(db: Session, user: User, question: str):
    if EMERGENCY_PATTERN.search(question):
        return {
            "answer": "This may be an emergency. Contact local emergency services or go to the nearest emergency department now. CareEase cannot assess emergencies.",
            "sources": [],
        }
    if MEDICAL_PATTERN.search(question):
        return _medical_guidance_answer(question)

    lowered = question.lower()
    if user.role == "patient" and any(
        phrase in lowered for phrase in (
            "my appointment", "my appointments", "status of my appointment",
            "status of my visit", "my visit status",
        )
    ):
        return {"answer": _live_patient_appointments(db, user), "sources": []}
    if user.role == "patient" and any(
        phrase in lowered for phrase in ("my queue", "my token", "queue position", "waiting time", "queue status")
    ):
        return {"answer": _live_patient_queue(db, user), "sources": []}

    has_schedule_intent = any(
        word in lowered
        for word in ("schedule", "availability", "available time", "available slot", "timings", "working hours")
    ) or ("hour" in lowered and any(term in lowered for term in ("doctor", "dr.", " dr ")))
    if has_schedule_intent:
        return {"answer": _doctor_schedule_answer(db, question), "sources": []}

    if "department" in lowered or "departments" in lowered:
        return {"answer": _department_answer(db), "sources": []}
    if any(term in lowered for term in ("doctor", "doctors", "specialist", "specialty")):
        return {"answer": _doctor_answer(db, question), "sources": []}
    if "book an appointment" in lowered or "how do i book" in lowered:
        return {
            "answer": "Sign in as a patient, choose a doctor and date, select an available time, and submit the booking. Reception can help with walk-in appointments.",
            "sources": [],
        }

    chunks = retrieve_relevant_chunks(db, question)
    context = "\n\n".join(
        f"[{chunk.title} | {chunk.category}]\n{chunk.content}" for chunk in chunks
    )
    answer = None
    external_enabled = os.getenv("AI_EXTERNAL_PROCESSING_ENABLED", "false").lower() == "true"
    generic_question = not re.search(r"\b(my|patient|appointment|queue|token)\b|\d|@", question, re.IGNORECASE)
    if chunks and external_enabled and generic_question:
        try:
            answer = generate_grounded_answer(question, context)
        except GeminiServiceError:
            answer = None
    sources = [
        {"title": chunk.title, "category": chunk.category, "source": chunk.source}
        for chunk in chunks
    ]
    return {"answer": answer or _fallback_answer(chunks), "sources": sources}
