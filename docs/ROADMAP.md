# UniversityOS — Six-Stage Development Roadmap

This roadmap tracks UniversityOS from its initial prototype to a mature, production-grade open-source University ERP suitable for **Winter of Code (WoC) 2027**.

---

## Stage 1: Foundation & Documentation ✅
- Complete pre-upgrade repository audit (`docs/PROJECT_AUDIT.md`)
- Unified Python dependency management (`requirements.txt`, `requirements-dev.txt`)
- Open-source community files (`README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md`)
- Architecture, database schema, setup, and API documentation

## Stage 2: Security & Authentication ✅
- Remove hardcoded default credentials and auto-seeding
- PBKDF2-SHA256 (600k iterations) password hashing
- Signed expiring JWTs with `RevokedToken` logout blocklist & `token_version`
- Server-enforced RBAC (`admin`, `faculty`, `student`)
- Rate limiting, strict CORS allowlist, centralized JSON errors, security headers (CSP)
- Token-based password reset & safe `flask init-admin` CLI command

## Stage 3: Core Academic Management ✅
- Normalized SQLAlchemy 2 models (`Department`, `Student`, `Faculty`, `Course`, `Enrollment`)
- Prerequisite support & course/faculty assignments
- Flask-Migrate / Alembic migrations in `database/migrations/`
- Admin CRUD dashboards with search and pagination

## Stage 4: Academic Operations ✅
- Bulk & single attendance tracking with percentage reports
- Assignment creation, student submissions, late status & grading
- Examination scheduling, marks entry, auto-grading, GPA calculation & publication
- Conflict-aware timetable scheduling
- Role/user notifications and auto-alerts

## Stage 5: Advanced Functionality (Planned — WoC 2027 Focus)
- CSV/PDF export for transcripts, attendance reports & timetables
- Automated timetable generation solver (constraint-based)
- SMTP email delivery for password resets and notifications
- HttpOnly refresh token rotation & CSRF defense
- Interactive charts (SVG/Canvas) for multi-term analytics
- Playwright end-to-end browser test suite

## Stage 6: Testing & Production Readiness (In Progress)
- ✅ Pytest backend & security suite (isolated in-memory DB)
- ✅ Ruff linting & JS syntax CI checks
- ✅ GitHub Actions CI, Dependabot & Docker Compose
- ⬜ Redis-backed distributed rate limiting & expired-token cleanup job
- ⬜ Automated PostgreSQL integration testing in CI
- ⬜ Accessibility (WCAG 2.1 AA) audit across all portals
