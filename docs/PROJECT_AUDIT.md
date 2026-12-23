# UniversityOS — Complete Repository Audit

**Audit Date:** December 23, 2026  
**Repository:** `https://github.com/sourasish-2006/University-Management-System`  
**Branch Audited:** `woc-2027-upgrade` (based on commit `2709328`)  
**Auditor Role:** Architecture, Security & Open-Source Readiness Review

> Note: This audit reflects the exact state of the repository **before** any upgrade changes were applied. No feature is marked working unless verified directly in source code.

---

## 1. Repository Inventory

| Path | Role | Status at Audit |
|---|---|---|
| `api/index.py` | Vercel WSGI entry point recombining `SCRIPT_NAME` + `PATH_INFO` | Present; delegates to `backend/python_service/app.py` |
| `backend/python_service/app.py` | Monolithic Flask app (333 lines) with all routes, DB init & seeding | Present; uncommitted local edits add `/api/user/forgot-password`, `/api/faculty/student-result`, `/api/student/results/<reg>` |
| `backend/python_service/models.py` | SQLAlchemy models (7 models, 200 lines) | Present; uncommitted local edit adds `StudentResult` |
| `backend/python_service/requirements.txt` | Python deps (`Flask`, `Flask-SQLAlchemy`, `Flask-Cors`) | Incomplete vs root `requirements.txt` |
| `requirements.txt` | Root Python deps for Vercel (adds `psycopg2-binary==2.9.9`, `greenlet==3.2.4`) | Drifted from `backend/python_service/requirements.txt`; pins older `greenlet` incompatible with Python 3.14 |
| `vercel.json` | Vercel v2 rewrites for `/api/*`, `/`, static assets, `*.html` | Present; SQLite falls back to ephemeral `/tmp/ums.db` |
| `frontend/html/*.html` | 5 static pages: `home`, `login`, `admin`, `faculty`, `student` | Present; inconsistent themes and missing links |
| `frontend/css/*.css` | 4 separate stylesheets (`home`, `admin`, `faculty`, `student`) | `admin.css` untracked; 3 incompatible palettes |
| `frontend/js/*.js` | 7 vanilla JS files (`auth`, `login`, `home`, `admin`, `admin_cms`, `faculty`, `student`) | Mixed `/api/...` vs `window.API_BASE + '/api/...'` calls |
| `scripts/update_api_urls.py` | One-off URL rewrite script | Hardcoded Windows path `r"e:\Coding\my projects\UMS"` |
| `docs/SRS.md` | Initial SRS document | **Outdated**: references non-existent Java/Spring Boot backend |
| `database/ums.db` | Local SQLite DB (ignored by `.gitignore`, not tracked in git) | Contains 3 users, 1 dept, 1 course, 3 CMS sections, 2 CMS items |
| `backend/python_service/src/`, `tests/`, `database/migrations/`, `docs/uml_diagrams/`, `frontend/assets/images/`, `tests/integration/` | Placeholder directories | Empty |
| `LICENSE` | MIT License (`Copyright (c) 2026 Sourasish Samadder`) | Present |
| `.gitignore` | Ignores `.env`, `*.db`, `.venv/`, caches | Present |

Missing repository fundamentals: `README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md`, `.env.example`, `.github/workflows/ci.yml`, `Dockerfile`, `docker-compose.yml`, automated test suite, Alembic/Flask-Migrate migrations.

---

## 2. Current Architecture

```
Browser (HTML/CSS/Vanilla JS)
    │  fetch('/api/...' or 'http://localhost:5000/api/...')
    ▼
Flask Monolith (backend/python_service/app.py)
    │  No auth middleware · No validation layer · CORS(*)
    ▼
SQLAlchemy Models (backend/python_service/models.py)
    │  db.create_all() at import time
    ▼
SQLite (database/ums.db or /tmp/ums.db on Vercel) / PostgreSQL (DATABASE_URL)
```

---

## 3. Verification of Existing Functionality

| Feature | Verified Status | Notes |
|---|---|---|
| Health check (`GET /api/health`) | Working | Returns static JSON |
| Login (`POST /api/login`) | Partially working | Verifies Werkzeug password hash, **but issues no token or server session**; frontend stores raw JSON in `sessionStorage` |
| Profile update (`POST /api/user/update`) | Insecure / Working | Trusts client-supplied `user_id` with no authentication |
| Forgot password (`POST /api/user/forgot-password`) | **Critically insecure** | Resets any user's password given only `username` and `new_password` |
| Departments (`GET/POST /api/departments`) | Working (unprotected) | No auth, no update/delete, no pagination |
| Courses (`GET/POST /api/courses`) | Working (unprotected) | No auth, no update/delete, unhandled `ValueError` on non-int credits |
| Landing Page CMS (`GET /api/public/landing-content`, `POST/DELETE /api/admin/landing-content/*`) | Working (unprotected) | Admin routes have zero auth; XSS risk on `title` and `link` |
| Exam Result Circulars (`GET /api/public/results`, `POST /api/faculty/results`) | Working (unprotected) | Upload endpoint has no auth or URL scheme validation |
| Individual Student Results (`POST /api/faculty/student-result`, `GET /api/student/results/<reg>`) | Working (unprotected) | Auto-creates user with password equal to `registration_number`; anyone can read any student's results |
| Student Dashboard & Attendance | **Static mock HTML** | Hardcoded `"6th Semester"` and `"85%"` |
| Faculty Students, Dashboard, Attendance, Profile | **Static/Stub** | Hardcoded `"Jane Doe"`, `"Mark Smith"`; menu cards trigger `alert()` |
| Admin Dashboard | Partial | Only Dept, Course, CMS, Settings; no analytics, users, students, faculty, exams, timetable, notifications |
| `admin.html` Logout | **Broken** | Plain `<a href="login.html">Logout</a>` never clears `sessionStorage` |

---

## 4. Critical Security Vulnerabilities

1. **[CRITICAL] Missing Authentication & Authorization on All Protected Endpoints**: Every admin, faculty, student, and user-update endpoint is publicly accessible without any credential or role check.
2. **[CRITICAL] Unauthenticated Account Takeover (`/api/user/forgot-password`)**: Any user can reset the `admin` password with one POST request.
3. **[CRITICAL] IDOR on `/api/user/update` and `/api/student/results/<registration_number>`**: Client controls target `user_id` and `registration_number`.
4. **[CRITICAL] Hardcoded Default Credentials & Auto-Seeding**: App seeds `admin`, `student123`, `faculty123` all with password `'password'` whenever `users` table is empty. `/api/faculty/student-result` creates student accounts with `password == registration_number`.
5. **[HIGH] Client-Side-Only Session (`sessionStorage`)**: No JWT or HttpOnly session cookie; editing `sessionStorage.ums_session` in DevTools bypasses portal gating.
6. **[HIGH] Stored XSS & `javascript:` URI Injection**: `innerHTML` interpolates database strings (`section.title`, `item.link`, `dept.name`, `course.title`, `result.subject`, `result.result_link`) in `home.js`, `admin.js`, `admin_cms.js`, and `student.js`.
7. **[HIGH] Wildcard CORS (`CORS(app)`)**: Allows any origin to call APIs.
8. **[HIGH] Werkzeug Debugger Exposed (`debug=True, host='0.0.0.0'`)**: Remote code execution risk if run outside localhost.
9. **[MEDIUM] No Rate Limiting**: Auth endpoints vulnerable to brute-force attacks.
10. **[MEDIUM] Exception Leakage**: Returns raw `str(e)` in JSON responses.
11. **[MEDIUM] Missing Security Headers**: No `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, or `Content-Security-Policy`.
12. **[MEDIUM] Missing Input Validation**: No email/username/password strength checks, no URL scheme allowlist, no integer bounds checking.

---

## 5. Technical Debt & Bugs

- **API base URL inconsistency**: `auth.js`, `admin_cms.js`, `faculty.js`, and `student.js` call relative `/api/...`, failing when frontend is opened on another origin/port while `admin.js` and `home.js` use `window.API_BASE`.
- **Race condition in `admin.js`**: `loadDepartments()` and `loadCourses()` execute before `Auth.checkSession('admin')`.
- **No database migrations**: `db.create_all()` runs on module import; `database/migrations/` is empty.
- **Unnormalized schema**: `StudentResult` has no FK to `users`, `students`, or `courses`; no `Student`, `Faculty`, `Enrollment`, `Attendance`, `Assignment`, `Submission`, `Examination`, `Timetable`, or `Notification` models.
- **No `updated_at` timestamps, indexes, or pagination**.
- **Duplicate/divergent `requirements.txt`** files across root and `backend/python_service/`.
- **Outdated `docs/SRS.md`** referencing Java/Spring Boot.
- **Hardcoded absolute path** in `scripts/update_api_urls.py`.
- **No automated tests or CI pipeline**.
- **Fragmented UI design**: 4 unrelated CSS themes, poor mobile nav on `home.html`, missing loading/empty/error states and confirmation dialogs.
- **Git hygiene**: Local uncommitted changes existed on `woc-2027-upgrade` prior to upgrade; `admin.css` was untracked.

---

## 6. Missing Features (Target UniversityOS Scope)

- Student management (profile, CRUD, department assignment, enrollment, search, pagination)
- Faculty management (profile, CRUD, course assignment)
- Course management (update/delete, credits, prerequisites, department & faculty assignment)
- Attendance management (mark, bulk mark, update, history, percentages, reports)
- Assignment & submission management (create, deadlines, submit, grade, status tracking)
- Examination & result management (schedule exams, record marks, auto-grade, GPA/CGPA, publish)
- Timetable management (create schedules, assign faculty/rooms, **conflict detection**)
- Notification system (announcements, assignment deadlines, exam alerts, read tracking)
- Administrative analytics (real DB counts, attendance rates, grade distributions, recent activity)
- Token-based password reset + authenticated password change + admin CLI initializer
- Modular Flask Blueprints + Service layer + Alembic migrations + Pytest + Ruff + GitHub Actions CI + Docker + Open-Source docs + WoC 2027 Issue Roadmap

---

## 7. Prioritized Implementation Plan

| Priority | Phase | Deliverables |
|---|---|---|
| **P0** | Security & Config Foundation | `config.py`, `extensions.py`, JWT auth + revocation + `token_version`, RBAC middleware, rate limiting, CORS allowlist, security headers, safe `init-admin` CLI, remove insecure defaults & open password reset |
| **P1** | Database Architecture & Migrations | Normalized SQLAlchemy models (preserving legacy tables), Flask-Migrate/Alembic setup in `database/migrations/`, `docs/DATABASE_SCHEMA.md` |
| **P2** | Modular REST APIs & Services | Blueprints + service layer + validation layer covering all 13+ modules, legacy compat routes, `docs/API_DOCUMENTATION.md` |
| **P3** | UI/UX Redesign & Live Integration | Unified UniversityOS design system, landing page with live stats, Admin/Faculty/Student dashboards wired to real APIs, XSS-safe DOM rendering, search/sort/pagination/toasts/modals |
| **P4** | Testing, CI/CD & Containerization | Pytest suite on isolated test DB, Ruff linting, JS syntax checks, `.github/workflows/ci.yml`, Dependabot, `Dockerfile`, `docker-compose.yml`, `.env.example` |
| **P5** | Open-Source & WoC 2027 Infrastructure | `README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md`, `docs/ARCHITECTURE.md`, `docs/DEVELOPMENT_SETUP.md`, `docs/ROADMAP.md`, `docs/WOC_ISSUE_ROADMAP.md` (28 issues), `docs/SECURITY_AUDIT.md` |
| **P6** | Final QA | Clean install verification, migrations test, full pytest + ruff + JS checks, live API & browser UI smoke test, secret scan, deployment config check |
