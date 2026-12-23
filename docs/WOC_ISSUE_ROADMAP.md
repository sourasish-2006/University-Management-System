# UniversityOS — Winter of Code (WoC) 2027 Issue Roadmap

> **Note:** These 28 issue proposals are prepared locally for maintainer review by **Sourasish Samadder**. None of these issues have been automatically published or assigned on GitHub.

**Available Labels:** `good first issue`, `beginner`, `intermediate`, `advanced`, `frontend`, `backend`, `database`, `security`, `documentation`, `testing`, `enhancement`, `bug`

---

## Beginner Issues (Issues 1–10)

### 1. Add Landing Page Screenshots to README
- **Labels:** `good first issue`, `beginner`, `documentation`
- **Problem:** `README.md` has a placeholder Screenshots section without visuals.
- **Expected Solution:** Capture clean desktop & mobile screenshots of Home, Login, Admin, Faculty, and Student portals (using dev seed data) into `docs/screenshots/` and embed them in `README.md`.
- **Relevant Modules:** `README.md`, `docs/screenshots/`
- **Acceptance Criteria:** Images load cleanly on GitHub, contain no real secrets/personal data, and include descriptive alt text.
- **Testing:** Visual check in Markdown preview.
- **Prerequisites:** Local setup with `flask seed-demo --confirm`.

### 2. Add Password Visibility Toggle on Login & Settings Forms
- **Labels:** `good first issue`, `beginner`, `frontend`, `enhancement`
- **Problem:** Users cannot preview typed passwords to catch typos.
- **Expected Solution:** Add accessible Show/Hide password toggle buttons (`aria-label`, `type="button"`) to `login.html`, `admin.html`, `faculty.html`, and `student.html` without inline JS handlers.
- **Relevant Modules:** `frontend/html/*.html`, `frontend/js/auth.js`
- **Acceptance Criteria:** Works via mouse & keyboard, keeps CSP compliance (`script-src 'self'`).
- **Testing:** `node --check` + manual verification across all 4 pages.
- **Prerequisites:** Basic HTML/CSS/JS.

### 3. Add Keyboard `Escape` Support for Closing Modals
- **Labels:** `good first issue`, `beginner`, `frontend`, `enhancement`
- **Problem:** Modals (reset password, enroll student, submit assignment, confirm dialog) only close on button click.
- **Expected Solution:** Close the top visible modal when `Escape` is pressed and restore focus cleanly.
- **Relevant Modules:** `frontend/js/auth.js`, `frontend/js/login.js`, `frontend/js/admin.js`, `frontend/js/student.js`
- **Acceptance Criteria:** Works on all modals and confirmation dialogs without console errors.
- **Testing:** Manual keyboard test + `node --check`.
- **Prerequisites:** Basic DOM event handling.

### 4. Add Inline Client-Side Password Strength Indicator
- **Labels:** `good first issue`, `beginner`, `frontend`, `security`
- **Problem:** Users only discover password policy requirements (≥ 8 chars, letter + number) after submitting.
- **Expected Solution:** Display live password rule feedback beneath New Password inputs.
- **Relevant Modules:** `frontend/css/design-system.css`, `frontend/js/auth.js`, `frontend/html/*.html`
- **Acceptance Criteria:** Matches server regex in `validators.py` and uses accessible status text.
- **Testing:** Manual checks with weak/valid passwords.
- **Prerequisites:** Basic JS/CSS.

### 5. Add Empty-State Illustrations & Action CTAs Across Portals
- **Labels:** `good first issue`, `beginner`, `frontend`, `enhancement`
- **Problem:** Several empty table/card states show plain single-line text.
- **Expected Solution:** Add consistent styled empty-state cards with helpful next-step hints (e.g., "No courses yet — add one above").
- **Relevant Modules:** `frontend/css/design-system.css`, `frontend/js/*.js`
- **Acceptance Criteria:** Clean on desktop & mobile; zero XSS risk.
- **Testing:** Test with a fresh empty DB.
- **Prerequisites:** CSS fundamentals.

### 6. Add GitHub Issue & Pull Request Templates
- **Labels:** `good first issue`, `beginner`, `documentation`
- **Problem:** Contributors lack structured templates for bugs, features, and PRs.
- **Expected Solution:** Create `.github/ISSUE_TEMPLATE/bug_report.yml`, `feature_request.yml`, and `.github/pull_request_template.md`.
- **Relevant Modules:** `.github/`
- **Acceptance Criteria:** Templates prompt for reproduction steps, affected role/endpoint, and test confirmation.
- **Testing:** YAML syntax validation.
- **Prerequisites:** GitHub Markdown/YAML basics.

### 7. Add Active Health Check Badge to Admin Topbar
- **Labels:** `good first issue`, `beginner`, `frontend`, `enhancement`
- **Problem:** Admins have no quick visual cue if the API/DB degrades.
- **Expected Solution:** Query `GET /api/health` on load and render a compact Healthy/Degraded indicator badge.
- **Relevant Modules:** `frontend/html/admin.html`, `frontend/js/admin.js`
- **Acceptance Criteria:** Gracefully handles network failure with tooltip message.
- **Testing:** Manual test with backend on and off.
- **Prerequisites:** `fetch` / async JS basics.

### 8. Document Example `curl` Workflows in API Docs
- **Labels:** `good first issue`, `beginner`, `documentation`
- **Problem:** `docs/API_DOCUMENTATION.md` lists endpoints concisely but could show runnable `curl` recipes for onboarding.
- **Expected Solution:** Add copy-pasteable `curl` examples for login, creating a department/course, marking attendance, and checking conflicts.
- **Relevant Modules:** `docs/API_DOCUMENTATION.md`
- **Acceptance Criteria:** All examples match actual JSON request/response schemas and pass against a local server.
- **Testing:** Run every example against local Flask server.
- **Prerequisites:** Basic REST / `curl`.

### 9. Add Table Column Sorting on Student & Course Lists
- **Labels:** `beginner`, `frontend`, `enhancement`
- **Problem:** Admins cannot sort loaded directory tables by code, name, or semester.
- **Expected Solution:** Add accessible clickable sort headers with ascending/descending arrows.
- **Relevant Modules:** `frontend/js/admin.js`, `frontend/css/design-system.css`
- **Acceptance Criteria:** Preserves XSS escaping via `UI.escapeHtml()` and handles null fields cleanly.
- **Testing:** Manual verification + `node --check`.
- **Prerequisites:** JS array sorting & DOM events.

### 10. Clean Up Legacy `scripts/update_api_urls.py`
- **Labels:** `good first issue`, `beginner`, `bug`, `documentation`
- **Problem:** `scripts/update_api_urls.py` contains a hardcoded Windows path and is obsolete after `auth.js`.
- **Expected Solution:** Either remove it cleanly (updating any docs) or generalize it using `pathlib.Path` relative paths with `--dry-run`.
- **Relevant Modules:** `scripts/update_api_urls.py`
- **Acceptance Criteria:** Zero hardcoded absolute user paths remain in the repo.
- **Testing:** Run script with `--dry-run` if kept.
- **Prerequisites:** Basic Python.

---

## Intermediate Issues (Issues 11–20)

### 11. Add Edit Modals for Students, Faculty, Departments & Courses
- **Labels:** `intermediate`, `frontend`, `enhancement`
- **Problem:** Backend supports `PUT/PATCH` for all four entities, but the Admin UI currently exposes Create and Delete only.
- **Expected Solution:** Add accessible Edit modals wired to `PATCH /api/students/:id`, `/api/faculty/:id`, `/api/departments/:id`, and `/api/courses/:id`.
- **Relevant Modules:** `frontend/html/admin.html`, `frontend/js/admin.js`
- **Acceptance Criteria:** Updates persist across page reload; validation errors display inline.
- **Testing:** Manual round-trip test for all 4 entities.
- **Prerequisites:** REST API & JS forms.

### 12. Course Prerequisite Selector & Enrollment Prerequisite Enforcement
- **Labels:** `intermediate`, `backend`, `frontend`, `enhancement`
- **Problem:** Backend stores `course_prerequisites`, but enrollment does not warn/verify prerequisites and Admin UI lacks a prerequisite multi-select.
- **Expected Solution:** Add prerequisite picker to Admin course form and check passed prerequisite courses on enrollment (with optional admin override flag).
- **Relevant Modules:** `routes/students.py`, `routes/courses.py`, `frontend/js/admin.js`
- **Acceptance Criteria:** Clear `400` response listing missing prerequisite codes; Pytest coverage added.
- **Testing:** Unit tests for met, unmet, and overridden prerequisites.
- **Prerequisites:** SQLAlchemy relationships.

### 13. CSV Export for Course Attendance Reports
- **Labels:** `intermediate`, `backend`, `frontend`, `enhancement`
- **Problem:** Faculty and admins need downloadable attendance spreadsheets for university compliance.
- **Expected Solution:** Add `GET /api/attendance/report?format=csv&course_id=...` with CSV formula-injection neutralization (prefix leading `=`, `+`, `-`, `@`).
- **Relevant Modules:** `routes/attendance.py`, `frontend/js/faculty.js`
- **Acceptance Criteria:** Authorized faculty/admin only; neutralizes spreadsheet formulas; valid UTF-8 CSV.
- **Testing:** Pytest asserting headers, content, RBAC, and formula escaping.
- **Prerequisites:** Python `csv` module, HTTP response headers.

### 14. Student Academic Transcript Download (Printable / PDF)
- **Labels:** `intermediate`, `backend`, `frontend`, `enhancement`
- **Problem:** Students can view results on screen but cannot export a formatted semester transcript.
- **Expected Solution:** Add print-friendly CSS view and/or server-generated transcript endpoint (`GET /api/student/me/transcript`) showing courses, marks, grades, credits, and CGPA.
- **Relevant Modules:** `routes/examinations.py`, `frontend/html/student.html`, `frontend/css/design-system.css`
- **Acceptance Criteria:** Shows only published results for authenticated student.
- **Testing:** Pytest + print preview test.
- **Prerequisites:** Flask responses & CSS `@media print`.

### 15. Bulk Student Import via Validated CSV
- **Labels:** `intermediate`, `backend`, `database`, `enhancement`
- **Problem:** Onboarding hundreds of students manually one-by-one is slow for admins.
- **Expected Solution:** Add `POST /api/students/import` accepting multipart CSV with dry-run preview, per-row validation error report, and strong random password generation (no default passwords!).
- **Relevant Modules:** `routes/students.py`, `schemas/validators.py`
- **Acceptance Criteria:** Atomic rollback or clear partial-report; rejects oversized files & malformed rows.
- **Testing:** Pytest with valid, duplicate, and invalid CSV fixtures.
- **Prerequisites:** File uploads & SQLAlchemy transactions.

### 16. Filterable & Sortable Search on Courses and Assignments
- **Labels:** `intermediate`, `backend`, `frontend`, `enhancement`
- **Problem:** Course catalog and assignments tables lack search/department/semester filter controls in the UI.
- **Expected Solution:** Wire existing backend query params (`search`, `department_id`, `faculty_id`) to filter bars in Admin, Faculty, and Student portals.
- **Relevant Modules:** `frontend/html/admin.html`, `frontend/js/admin.js`, `routes/courses.py`, `routes/assignments.py`
- **Acceptance Criteria:** Debounced search input and working pagination controls.
- **Testing:** Manual & API query-param Pytest checks.
- **Prerequisites:** REST query params & JS event handling.

### 17. Automated Overdue Assignment & Low-Attendance Alerts
- **Labels:** `intermediate`, `backend`, `enhancement`
- **Problem:** Students are notified when assignments are created, but not when deadlines approach or attendance drops below 75%.
- **Expected Solution:** Add Flask CLI command `flask send-academic-alerts` generating deduplicated `Notification` rows for < 75% attendance and assignments due within 48 hours.
- **Relevant Modules:** `app.py`, `services/`, `models/content.py`
- **Acceptance Criteria:** Idempotent (running twice does not create duplicate alerts).
- **Testing:** Pytest invoking CLI runner with seeded dates.
- **Prerequisites:** Flask CLI & datetime queries.

### 18. Per-User Read Receipts for Broadcast Notifications
- **Labels:** `intermediate`, `database`, `backend`
- **Problem:** Currently `Notification.is_read` is a single boolean on broadcast rows, so one student marking a broadcast read marks it read for everyone.
- **Expected Solution:** Introduce a `NotificationRead(notification_id, user_id, read_at)` association table + Alembic migration and scope `is_read` per authenticated user.
- **Relevant Modules:** `models/content.py`, `routes/notifications.py`, `database/migrations/`
- **Acceptance Criteria:** Student A marking a broadcast read does not affect Student B's unread state.
- **Testing:** Alembic upgrade/downgrade test + Pytest multi-student test.
- **Prerequisites:** SQLAlchemy M2M & Alembic.

### 19. Add Unit Tests for `validators.py` and `grading_service.py`
- **Labels:** `intermediate`, `testing`, `backend`
- **Problem:** Edge cases in URL parsing, time bounds, and grade boundary thresholds need dedicated unit tests.
- **Expected Solution:** Add `test_validators.py` and `test_grading_service.py` testing boundary marks (`0`, `35`, `40`, `50`, `60`, `70`, `80`, `90`, `100`), malformed dates, and tricky URI schemes (`data:`, `vbscript:`, `//evil.com`).
- **Relevant Modules:** `backend/python_service/tests/`
- **Acceptance Criteria:** Fast, isolated unit tests running under `pytest -v`.
- **Testing:** `pytest -v` and `ruff check`.
- **Prerequisites:** Pytest basics.

### 20. Add PostgreSQL Integration Job to GitHub Actions CI
- **Labels:** `intermediate`, `testing`, `backend`
- **Problem:** CI validates migrations and tests on SQLite only, not PostgreSQL.
- **Expected Solution:** Add a CI job with a `postgres:16-alpine` service container running `flask db upgrade` and `pytest`.
- **Relevant Modules:** `.github/workflows/ci.yml`
- **Acceptance Criteria:** Both SQLite and PostgreSQL test jobs pass cleanly.
- **Testing:** GitHub Actions PR run.
- **Prerequisites:** GitHub Actions & PostgreSQL.

---

## Advanced Issues (Issues 21–28)

### 21. Constraint-Based Automatic Timetable Generator
- **Labels:** `advanced`, `backend`, `enhancement`
- **Problem:** Admins currently schedule timetable slots manually one at a time.
- **Expected Solution:** Implement a service using backtracking or constraint satisfaction (`services/timetable_generator.py`) that proposes conflict-free weekly slots given courses, faculty availability, rooms, and preferred hours.
- **Relevant Modules:** `services/timetable_service.py`, `routes/timetable.py`
- **Acceptance Criteria:** Returns a valid preview schedule without mutating DB until admin confirms; zero room/faculty/course conflicts.
- **Testing:** Pytest stress test with competing rooms & faculty.
- **Prerequisites:** Algorithms / CSP modeling.

### 22. Rotating HttpOnly Refresh Tokens & CSRF Protection
- **Labels:** `advanced`, `security`, `backend`, `frontend`
- **Problem:** Bearer tokens in `sessionStorage` require re-login every hour and expose tokens to same-origin scripts if CSP were ever weakened.
- **Expected Solution:** Add short-lived access tokens paired with rotating HttpOnly `SameSite=Lax` refresh cookies stored hashed in DB + double-submit CSRF validation.
- **Relevant Modules:** `routes/auth.py`, `middleware/auth.py`, `models/user.py`, `frontend/js/auth.js`
- **Acceptance Criteria:** Refresh rotates token family and detects replay attacks; logout revokes family.
- **Testing:** Security Pytest covering rotation, expiry, replay, and CSRF rejection.
- **Prerequisites:** Web security, JWT & cookie flags.

### 23. SMTP / Transactional Email Integration for Password Resets
- **Labels:** `advanced`, `backend`, `security`, `enhancement`
- **Problem:** Password reset tokens are stored securely but have no SMTP delivery adapter yet.
- **Expected Solution:** Create a pluggable mailer interface (`services/email_service.py`) supporting console (dev) and SMTP TLS (prod) configured solely via env vars.
- **Relevant Modules:** `services/`, `config.py`, `routes/auth.py`, `.env.example`
- **Acceptance Criteria:** Zero real credentials committed; gracefully handles mail failure without leaking account existence.
- **Testing:** Pytest with mocked SMTP transport.
- **Prerequisites:** Python `smtplib` / TLS & env config.

### 24. Redis-Backed Distributed Rate Limiting & Revoked Token Cleanup
- **Labels:** `advanced`, `backend`, `security`
- **Problem:** In-memory rate limits reset per worker/restart and `revoked_tokens` rows accumulate over time.
- **Expected Solution:** Document/wire optional Redis container in `docker-compose.yml` for `RATELIMIT_STORAGE_URI` and add `flask purge-revoked-tokens` CLI command.
- **Relevant Modules:** `docker-compose.yml`, `app.py`, `config.py`
- **Acceptance Criteria:** Works with memory fallback locally and Redis in Docker/prod; purge deletes only expired rows.
- **Testing:** Pytest verifying active tokens are kept and expired tokens are purged.
- **Prerequisites:** Redis & Gunicorn multi-worker concepts.

### 25. Playwright End-to-End Browser Test Suite
- **Labels:** `advanced`, `testing`, `frontend`
- **Problem:** Current tests verify APIs via Flask Test Client, not full browser interactions.
- **Expected Solution:** Add Playwright tests covering landing page stats, login/logout for all 3 roles, department/course creation, timetable conflict warning banner, and mobile menu toggle.
- **Relevant Modules:** `tests/e2e/`, `.github/workflows/ci.yml`
- **Acceptance Criteria:** Fails on console errors or broken flows; runs headless against a temporary test DB.
- **Testing:** `pytest tests/e2e` or `npx playwright test`.
- **Prerequisites:** Playwright & async browser testing.

### 26. Interactive Analytics Charts & Multi-Semester Trend Reports
- **Labels:** `advanced`, `frontend`, `backend`, `enhancement`
- **Problem:** Admin analytics currently show single-snapshot bars.
- **Expected Solution:** Add term-over-term endpoints for attendance trends, pass/fail rates, and department GPA averages rendered with accessible lightweight SVG charts (zero bloat, CSP-safe).
- **Relevant Modules:** `services/analytics_service.py`, `routes/analytics.py`, `frontend/js/admin.js`
- **Acceptance Criteria:** Charts respect responsive widths and degrade cleanly when empty.
- **Testing:** Pytest verifying multi-term aggregations.
- **Prerequisites:** SQLAlchemy aggregations & SVG/Canvas.

### 27. WCAG 2.1 AA Accessibility Audit & Remediation
- **Labels:** `advanced`, `frontend`, `enhancement`
- **Problem:** Full screen-reader, focus-trap, and color-contrast audits have not yet been automated.
- **Expected Solution:** Run axe-core / Lighthouse checks on all 5 pages, fix contrast ratios, implement modal focus trapping, add skip-to-content links, and document results.
- **Relevant Modules:** `frontend/html/*.html`, `frontend/css/*.css`, `frontend/js/*.js`
- **Acceptance Criteria:** Zero critical/serious axe violations across all pages.
- **Testing:** axe-core automated report.
- **Prerequisites:** ARIA, keyboard UX & contrast standards.

### 28. Query Performance Profiling & N+1 Elimination
- **Labels:** `advanced`, `database`, `backend`
- **Problem:** Serializers like `Department.to_dict(include_counts=True)` and `Course.to_dict()` lazy-load relationships, which can cause N+1 queries on large catalogs.
- **Expected Solution:** Profile SQL query counts with SQLAlchemy event listeners, adopt `selectinload`/`joinedload` and grouped count queries, and add regression assertions.
- **Relevant Modules:** `routes/departments.py`, `routes/courses.py`, `services/analytics_service.py`
- **Acceptance Criteria:** Listing 50 courses/departments executes a constant O(1) number of SQL queries.
- **Testing:** Pytest asserting SQL statement count stays bounded.
- **Prerequisites:** SQLAlchemy query loading strategies.
