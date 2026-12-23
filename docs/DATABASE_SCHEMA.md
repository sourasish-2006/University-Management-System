# UniversityOS — Database Schema

UniversityOS uses **SQLAlchemy 2** with **Flask-Migrate / Alembic** (`database/migrations/`). SQLite is supported for local development and automated testing; PostgreSQL is recommended for production.

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o| STUDENTS : "has profile"
    USERS ||--o| FACULTY : "has profile"
    USERS ||--o{ REVOKED_TOKENS : "revokes"
    USERS ||--o{ NOTIFICATIONS : "receives"
    USERS ||--o{ ACTIVITY_LOGS : "performs"

    DEPARTMENTS ||--o{ STUDENTS : "enrolls"
    DEPARTMENTS ||--o{ FACULTY : "employs"
    DEPARTMENTS ||--o{ COURSES : "offers"

    FACULTY ||--o{ COURSES : "teaches"
    FACULTY ||--o{ TIMETABLES : "assigned"

    COURSES ||--o{ ENROLLMENTS : "has"
    STUDENTS ||--o{ ENROLLMENTS : "registers"

    COURSES ||--o{ ATTENDANCE : "tracks"
    STUDENTS ||--o{ ATTENDANCE : "recorded"

    COURSES ||--o{ ASSIGNMENTS : "contains"
    ASSIGNMENTS ||--o{ SUBMISSIONS : "receives"
    STUDENTS ||--o{ SUBMISSIONS : "submits"

    COURSES ||--o{ EXAMINATIONS : "schedules"
    EXAMINATIONS ||--o{ EXAM_RESULTS : "produces"
    STUDENTS ||--o{ EXAM_RESULTS : "earns"

    COURSES ||--o{ TIMETABLES : "scheduled"
    COURSES }o--o{ COURSES : "prerequisites"

    LANDING_PAGE_SECTIONS ||--o{ LANDING_PAGE_ITEMS : "contains"
```

---

## 2. Tables Overview

| Table | Purpose | Key Constraints & Indexes |
|---|---|---|
| `users` | Authentication & roles (`admin`, `faculty`, `student`), `token_version`, reset token hash | Unique indexed `username`, `email`; indexed `role`, `reset_token_hash` |
| `revoked_tokens` | Server-side JWT logout blocklist | Unique indexed `jti`; indexed `expires_at` |
| `departments` | Academic departments | Unique indexed `code`, `name` |
| `students` | Student profiles linked 1:1 to `users` | Unique `user_id`, unique `registration_number`, FK `department_id` |
| `faculty` | Faculty profiles linked 1:1 to `users` | Unique `user_id`, unique `employee_id`, FK `department_id` |
| `courses` | Course catalog linked to department & faculty | Unique `course_code`, FKs `department_id` (`RESTRICT`), `faculty_id` (`SET NULL`) |
| `course_prerequisites` | Self-referencing M2M prerequisite mapping | Composite PK `(course_id, prerequisite_id)` |
| `enrollments` | Student course registrations per term | Unique `(student_id, course_id, academic_term)` |
| `attendance` | Daily course attendance (`present`, `absent`, `late`, `excused`) | Unique `(course_id, student_id, date)` |
| `assignments` | Coursework definitions & deadlines | FK `course_id`, indexed `due_date` |
| `submissions` | Student assignment submissions & grades | Unique `(assignment_id, student_id)` |
| `examinations` | Scheduled exams (`midterm`, `final`, `quiz`, `practical`) | FK `course_id`, indexed `exam_date`, `results_published` |
| `exam_results` | Normalized graded student exam results & grade points | Unique `(examination_id, student_id)` |
| `timetables` | Weekly class schedule slots | Indexed `day_of_week`, `classroom`, `academic_term`, `course_id`, `faculty_id` |
| `notifications` | User-targeted or role-broadcast academic alerts | Indexed `user_id`, `target_role` |
| `activity_logs` | Audit trail for admin dashboard | Indexed `actor_id`, `action`, `created_at` |
| `landing_page_sections` | CMS navigation sections | Unique `title` |
| `landing_page_items` | CMS navigation items | FK `section_id` (`CASCADE`) |
| `examination_results` | Legacy UG/PG PDF circular links (backward compat) | Indexed `parent_level`, `program` |
| `student_results` | Legacy flat student results (backward compat) | Indexed `registration_number` |

All core entities include `created_at` and `updated_at` UTC timestamps via `TimestampMixin`.

---

## 3. Running Migrations

```bash
export FLASK_APP=backend.python_service.app:app

# Apply all pending migrations
flask db upgrade --directory database/migrations

# Create a new migration after editing models
flask db migrate --directory database/migrations -m "Describe schema change"

# Roll back one migration
flask db downgrade --directory database/migrations
```

### Upgrading an Existing Pre-v2.0 SQLite Database

Back up `database/ums.db` first. Because pre-v2.0 tables (`users`, `departments`, `courses`, `landing_page_sections`, `landing_page_items`, `examination_results`, `student_results`) lacked columns such as `users.token_version`, `departments.code`, and `updated_at`, either:
- Initialize a fresh database via `flask db upgrade --directory database/migrations` + `flask init-admin`, **or**
- Export existing records, run `flask db upgrade` on a clean database, and re-import data cleanly.
