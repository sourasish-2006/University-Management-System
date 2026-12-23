# UniversityOS — System Architecture

## 1. Layered Architecture

```mermaid
flowchart TD
    UI["Frontend Portals (HTML5 / CSS3 / Vanilla JS)"]
    UI -->|HTTPS JSON + Bearer JWT| API["Flask REST API Blueprints (/api/*)"]
    API --> AUTH["Authentication & RBAC Middleware"]
    AUTH --> VAL["Request Validators & Pagination Schemas"]
    VAL --> SVC["Business Logic Services"]
    SVC --> ORM["SQLAlchemy 2 ORM + Alembic Migrations"]
    ORM --> DB[("PostgreSQL (Production) / SQLite (Dev & Test)")]

    AUTH -.-> REV["RevokedToken & token_version Check"]
    SVC -.-> LOG["ActivityLog Audit Trail"]
    SVC -.-> NOTIF["Notification Dispatch"]
```

---

## 2. Repository Structure

```text
University-Management-System/
├── api/
│   └── index.py                     # Vercel WSGI entry point
├── backend/
│   └── python_service/
│       ├── app.py                   # create_app() factory, local static server, CLI commands
│       ├── config.py                # Dev / Testing / Production env configuration
│       ├── extensions.py            # Shared db, migrate, cors, limiter instances
│       ├── models/                  # Normalized SQLAlchemy ORM models
│       │   ├── user.py              # User, RevokedToken, TimestampMixin
│       │   ├── academic.py          # Department, Student, Faculty, Course, Enrollment
│       │   ├── operations.py        # Attendance, Assignment, Submission, Examination, ExaminationResult, Timetable
│       │   └── content.py           # CMS, ResultCircular, StudentResult, Notification, ActivityLog
│       ├── middleware/
│       │   ├── auth.py              # JWT creation/decoding, revocation, RBAC, activity logging
│       │   └── errors.py            # Centralized JSON error handlers & security headers
│       ├── schemas/
│       │   └── validators.py        # Input validation, URL hygiene, pagination helpers
│       ├── services/
│       │   ├── grading_service.py   # Letter grade & credit-weighted GPA computation
│       │   ├── timetable_service.py # Classroom, faculty & course conflict detector
│       │   └── analytics_service.py # Live aggregates for public/admin/faculty/student views
│       ├── routes/                  # 14 modular Flask Blueprints
│       └── tests/                   # Pytest suite (isolated in-memory SQLite DB)
├── database/
│   └── migrations/                  # Alembic / Flask-Migrate schema versions
├── frontend/
│   ├── css/                         # Unified design-system.css + portal helpers
│   ├── html/                        # home, login, admin, faculty, student pages
│   └── js/                          # Shared auth.js (Api, UI, Auth) + page controllers
├── docs/                            # Audits, architecture, API, schema, setup, roadmap
├── .github/
│   ├── workflows/ci.yml             # Ruff + Migration + Pytest + JS syntax + Config check
│   └── dependabot.yml
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── .env.example
└── vercel.json
```

---

## 3. Request Lifecycle

1. **Client Request:** Frontend sends `Authorization: Bearer <jwt>` and JSON body via `Api.request()` in `frontend/js/auth.js`.
2. **CORS & Rate Limit:** Flask-Cors validates the `Origin` against `CORS_ORIGINS`. Flask-Limiter enforces per-endpoint limits.
3. **Authentication & RBAC:** `@require_auth` / `@require_role` verifies JWT signature & expiry, checks `RevokedToken`, loads the `User` from DB, verifies `is_active` and `token_version`, and checks the server-stored `role`.
4. **Validation:** Route handlers validate types, bounds, formats, and URL schemes via `schemas/validators.py`.
5. **Business Logic:** Complex rules (timetable conflict checks, GPA/grade computation, live analytics aggregation, cross-course authorization) run in `services/` and route guards.
6. **Persistence & Audit:** SQLAlchemy commits changes atomically alongside an `ActivityLog` record and any triggered `Notification` rows.
7. **Response & Headers:** Centralized error handlers ensure consistent JSON errors (`{"error": ..., "code": ...}`), and `after_request` attaches security headers including CSP and `X-Content-Type-Options`.

---

## 4. Key Design Decisions

- **Keeping Vanilla HTML/CSS/JS:** Preserves contributor accessibility for students and matches the original repository stack without adding heavy JS build tooling.
- **JWT + DB Revocation (`RevokedToken` + `token_version`):** Works cleanly on stateless serverless platforms (Vercel) while still supporting immediate server-side logout and password-change invalidation.
- **Backward Compatibility:** Preserves existing `examination_results` and `student_results` tables and `/api/departments`, `/api/courses`, `/api/public/*`, `/api/login`, and `/api/student/results/<reg>` endpoints (with proper security enforcement).
