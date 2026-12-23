# Changelog

All notable changes to **UniversityOS** are documented in this file.  
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [2.0.0] - 2026-12-23 (WoC 2027 Readiness Upgrade)

### Added
- **Security & Auth:** JWT access tokens (`PyJWT`), server-side logout revocation (`RevokedToken`), `token_version` invalidation on password change/reset, strict `@require_auth` / `@require_role` RBAC decorators, Flask-Limiter rate limiting, explicit CORS allowlist, security headers (CSP, X-Frame-Options, nosniff, Referrer-Policy, HSTS), token-based password reset, and safe `flask init-admin` CLI bootstrap.
- **Database Architecture:** Normalized SQLAlchemy package (`backend/python_service/models/`) with `User`, `RevokedToken`, `Department`, `Student`, `Faculty`, `Course`, `Enrollment`, `course_prerequisites`, `Attendance`, `Assignment`, `Submission`, `Examination`, `ExaminationResult`, `Timetable`, `Notification`, `ActivityLog`, plus preserved `LandingPageSection`, `LandingPageItem`, `ResultCircular`, and `StudentResult`.
- **Migrations:** Flask-Migrate / Alembic initialized at `database/migrations/` with initial migration `0385dc0ae373`.
- **Modular REST APIs:** 14 Flask Blueprints covering health, auth, admin users/activity, departments, courses, students, faculty, attendance, assignments/submissions, examinations/results/GPA, conflict-checked timetable, notifications, landing CMS, and analytics.
- **UI/UX Redesign:** Unified responsive `design-system.css`, redesigned Landing Page with live stats, tabbed Login portal, and full Admin, Faculty, and Student dashboards connected to live backend APIs with XSS-safe DOM rendering and CSP compliance.
- **Testing & DevOps:** 22 Pytest tests on isolated in-memory DB, `pyproject.toml` (Ruff + Pytest config), `.env.example`, `Dockerfile`, `docker-compose.yml`, `.dockerignore`, `.github/workflows/ci.yml`, and `.github/dependabot.yml`.
- **Open-Source Documentation:** `README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `docs/PROJECT_AUDIT.md`, `docs/SECURITY_AUDIT.md`, `docs/ARCHITECTURE.md`, `docs/DATABASE_SCHEMA.md`, `docs/API_DOCUMENTATION.md`, `docs/DEVELOPMENT_SETUP.md`, `docs/ROADMAP.md`, and `docs/WOC_ISSUE_ROADMAP.md` (28 curated issues).

### Removed / Deprecated
- Removed insecure hardcoded default credentials (`admin`/`student123`/`faculty123` with password `'password'`).
- Disabled unauthenticated password reset endpoint (`POST /api/user/forgot-password` now returns `410 Gone`).
- Removed automatic student account creation with password equal to `registration_number`.
- Replaced `db.create_all()` import-time production behavior with opt-in `AUTO_CREATE_TABLES` and Alembic migrations.

### Security
- Fixed unauthenticated access on all admin, faculty, and student endpoints.
- Fixed IDOR on `/api/user/update` and `/api/student/results/<registration_number>`.
- Fixed stored XSS and `javascript:` URI injection risks in frontend templates and backend URL inputs.
- Removed exposed Werkzeug debugger (`debug=True, host='0.0.0.0'`) default.

## [1.0.0] - 2026 (Initial UMS Prototype)
- Initial Flask monolith (`app.py`, `models.py`), Vercel configuration, and basic HTML/CSS/JS portals.
