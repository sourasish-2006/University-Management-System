# UniversityOS — Security Audit & Hardening Report

**Date:** December 23, 2026  
**Scope:** Backend REST API, Authentication, Database Models, Frontend DOM/XSS, Configuration & Deployment

---

## 1. Executive Summary

Prior to the v2.0 upgrade, the application lacked server-side authentication, authorization, input validation, rate limiting, and XSS escaping, and exposed an unauthenticated password-reset takeover endpoint alongside hardcoded default credentials.

All **Critical**, **High**, and **Medium** issues identified in the audit have been remediated and verified with automated Pytest security tests.

---

## 2. Vulnerability Remediation Matrix

| ID | Severity | Vulnerability (Pre-Upgrade) | Remediation Applied | Verification |
|---|---|---|---|---|
| SEC-01 | CRITICAL | Zero auth/RBAC on admin, faculty, and student endpoints | Added `@require_auth` and `@require_role(...)` checking DB-loaded active user & role | `test_rbac.py` |
| SEC-02 | CRITICAL | Unauthenticated takeover via `POST /api/user/forgot-password` | Disabled legacy route (`410 Gone`). Replaced with single-use hashed expiring token reset (`POST /api/auth/forgot-password` + `/api/auth/reset-password`) | `test_auth.py` |
| SEC-03 | CRITICAL | IDOR on `POST /api/user/update` (trusted client `user_id`) | Route bound strictly to `g.current_user.id`; blocks self-modification of `role` or `is_active` | `test_rbac.py` |
| SEC-04 | CRITICAL | IDOR on `GET /api/student/results/<reg_no>` | Enforces ownership for students (`username` or own `registration_number`) | `test_rbac.py` |
| SEC-05 | CRITICAL | Hardcoded default accounts (`admin`/`student123`/`faculty123` with `'password'`) & auto-creating students with `password == reg_no` | Removed all auto-seeding. Added `flask init-admin` (prompts/env + password strength policy) and opt-in dev-only `flask seed-demo --confirm` | `test_auth.py` |
| SEC-06 | HIGH | Client-only `sessionStorage` auth (no server session/JWT) | Issued signed expiring HS256 JWTs (`PyJWT`) with `jti` revocation table (`RevokedToken`) and `token_version` invalidation on password change/reset/deactivation | `test_auth.py` |
| SEC-07 | HIGH | Stored XSS & `javascript:` URI injection in `innerHTML` | Added `UI.escapeHtml()` and `UI.safeUrl()` across all JS templates; server-side `validate_url()` rejects `javascript:` / `data:` / `vbscript:` | `test_rbac.py` |
| SEC-08 | HIGH | Wildcard `CORS(app)` | Replaced with explicit `CORS_ORIGINS` allowlist; production startup rejects `*` | `config.py` |
| SEC-09 | HIGH | `app.run(debug=True, host='0.0.0.0')` exposing debugger | Defaults to `host='127.0.0.1'`, `debug=false`; Dockerfile runs Gunicorn as non-root `appuser` | `app.py`, `Dockerfile` |
| SEC-10 | MEDIUM | No rate limiting on auth routes | Integrated `Flask-Limiter` (`10/min` login & password change, `5/min` reset routes) | `routes/auth.py` |
| SEC-11 | MEDIUM | Raw exception strings (`str(e)`) leaked in JSON | Centralized JSON error handlers return safe generic messages and log internals server-side | `middleware/errors.py` |
| SEC-12 | MEDIUM | Missing HTTP security headers | Sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `Content-Security-Policy` (`script-src 'self'`), and HSTS in non-debug deployments | `test_rbac.py` |
| SEC-13 | MEDIUM | Missing input bounds/type validation | Strict validators for username, email, password (≥ 8 chars, letter + digit), URLs, ints, floats, dates, times, and 1 MB max body size | `schemas/validators.py` |
| SEC-14 | LOW | Weak password hashing defaults / missing strength rules | Explicit `pbkdf2:sha256:600000` via Werkzeug | `models/user.py` |

---

## 3. Architecture Security Design

- **Server-Derived Identity:** Every protected endpoint derives identity solely from the verified JWT's `sub` claim, then re-loads the `User` row from the database to check `is_active`, `role`, and `token_version`.
- **Cross-Course & Cross-Student Isolation:**
  - Students can view only their own profile, enrollments, attendance, assignments, submissions, published results, timetable, and notifications.
  - Faculty can modify attendance, assignments, submissions, and exam marks **only for courses assigned to them**.
  - Admins cannot accidentally delete or deactivate their own active admin account.
- **No Secrets in Source Control:** Production configuration validates that `SECRET_KEY` and `JWT_SECRET_KEY` are supplied via environment variables and are at least 32 characters long. `.env` is ignored by `.gitignore` and `.dockerignore`, and verified absent in CI.
- **CSP Compliance:** Frontend contains zero inline `<script>` tags and zero inline event handler attributes (`onclick=...`). All interactivity uses `addEventListener` and event delegation.

---

## 4. Known Limitations & Future Security Enhancements

These items are intentionally documented for transparency and tracked in [`WOC_ISSUE_ROADMAP.md`](WOC_ISSUE_ROADMAP.md):

1. **Refresh Tokens / HttpOnly Cookie Option:** Current SPA uses short-lived Bearer JWTs stored in `sessionStorage` paired with CSP and strict XSS escaping. Adding rotating HttpOnly refresh cookies with CSRF double-submit tokens is a planned advanced enhancement.
2. **SMTP Email Delivery for Reset Tokens:** Reset token generation and hashed single-use verification are complete; integrating an SMTP/SendGrid provider for out-of-band delivery is required before enabling public self-service resets in production.
3. **Distributed Rate-Limit Store:** Default `RATELIMIT_STORAGE_URI=memory://` is per-process. Multi-worker production deployments should point this to Redis (e.g., `redis://...`).
4. **RevokedToken Cleanup Job:** Expired rows in `revoked_tokens` should be purged periodically via cron/scheduled task.
5. **Existing Local SQLite Password Hygiene:** Local `database/ums.db` (ignored by git) still contains pre-upgrade accounts created manually by the developer. Rotate those passwords or initialize a fresh database with `flask db upgrade` and `flask init-admin`.
