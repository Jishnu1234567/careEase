# CareEase

CareEase is a FastAPI hospital management system backed by SQLAlchemy and MySQL. The backend is organized into API endpoints, schemas, services, models, and Alembic migrations.

## Local setup (Windows PowerShell)

From the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` locally with the MySQL connection values and a fresh `SECRET_KEY`. Generate a key with:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Create the `careease_db` database in MySQL, then apply migrations and bootstrap the first administrator:

```powershell
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m app.database.create_admin
```

Run the API:

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

Open Swagger UI at <http://127.0.0.1:8000/docs>.

`.env` is ignored by Git. Do not commit database passwords, JWT signing keys, or provider API keys.

## Local fictional demo data

After migrations, run this once from the project root to create sample departments, doctor profiles, and weekly schedules:

```powershell
.\.venv\Scripts\python.exe -m app.database.seed_demo_data
```

The script is safe to rerun. It preserves existing rows and creates three fictional departments (General Medicine, Cardiology, Pediatrics) with three clearly marked fictional doctor profiles and sample weekly schedules. For each new doctor login, it prompts for a password in the terminal; credentials are never hardcoded or printed. Do not present these sample clinicians as real hospital staff. Use the admin account to add or update production data.

## Data stored by CareEase

- **Users:** name, email, optional phone, Argon2 password hash, role, active status, and timestamps.
- **Patients:** user link plus date of birth, gender, blood group, address, and emergency contact fields. Medical history is not currently collected.
- **Departments:** name, description, active status, and timestamps.
- **Doctors:** linked doctor user, department, qualifications, specialty, optional registration number, experience, fee, biography, and active status.
- **Doctor schedules:** weekday, working hours, slot length, and active status.
- **Appointments:** patient and doctor references, date/time, status, visit reason, cancellation reason, and timestamps.
- **Queue tokens:** appointment/doctor references, daily number, queue status, and call/completion timestamps.
- **Assistant knowledge:** admin-entered public hospital information, source/category, chunk text, optional embedding, active status, and timestamps. Do not upload patient records.

## Automated local checks

The core service suite uses an in-memory SQLite database and does not need MySQL credentials:

```powershell
.\.venv\Scripts\python.exe -m unittest test_core_services -v
```

This suite covers schedule validation, appointment slots and conflicts, queue token flows, patient profile updates, staff account rules, dashboard data, and reporting aggregates.

## Implemented API areas

- Patient registration and login, plus JWT-protected operations.
- Public department and active doctor discovery; administrator-only department and doctor management.
- Administrator-only doctor schedule management, with public retrieval of active schedules.
- Appointment availability, booking, rescheduling, cancellation, patient history, and staff lists.
- Queue token issuance, position and wait estimates, call-next, status transitions, and appointment synchronization.
- Patient, doctor, and operations dashboard data.
- Administrator reports for appointment status, completion, queue wait, department staffing, and doctor workload.
- Patient self-service profile access, staff patient search, and appointment-scoped doctor profile access.
- Administrator bootstrap and staff account management.
- A hospital FAQ assistant with hybrid keyword/embedding retrieval, low-confidence filtering, emergency and medical-safety responses, live patient-owned appointment and queue answers, live doctor schedules and dated availability, and administrator knowledge-base management in the dashboard.
- Optional Gemini embeddings and grounded answers. External processing is disabled by default; configure `AI_EXTERNAL_PROCESSING_ENABLED=true` and `GEMINI_API_KEY` locally to enable it. Ingest public hospital information only, not patient data.
- Optional appointment and queue emails through SMTP. Delivery stays disabled unless SMTP settings are configured.
- Server-rendered responsive web pages for public discovery, login/registration, and role-specific patient, doctor, receptionist, and administrator dashboards. Admin dashboards include department/doctor/staff/schedule controls and report summaries; reception workflows include patient search, booking, check-in, and queue actions.

## Remaining roadmap

The application is still in active development. Production deployment, password reset by email, appointment reminder scheduling, and end-to-end MySQL/Swagger verification remain to be completed. Password changes are available to signed-in users. The knowledge-chunk migration must be applied with `alembic upgrade head` before using knowledge ingestion. Live database checks require a valid local `.env` and a running MySQL server. Configure `SQLALCHEMY_ECHO=true` only when you intentionally need SQL debug logs; it is off by default to avoid logging patient-related query values.
