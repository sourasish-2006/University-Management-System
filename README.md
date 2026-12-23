# UniversityOS

**Open-Source University Management & Academic Administration Platform**

UniversityOS is a modular, security-hardened, open-source University ERP designed for students, faculty members, and university administrators. Built with **Python (Flask)**, **SQLAlchemy + Alembic**, and **HTML5/CSS3/Vanilla JavaScript**, it supports SQLite for frictionless local development and PostgreSQL for production deployments.

> **Maintainer:** Sourasish Samadder ([@sourasish-2006](https://github.com/sourasish-2006))  
> **Repository:** https://github.com/sourasish-2006/University-Management-System  
> **License:** [MIT](LICENSE)

---

## Key Features

- **Security-First Authentication & RBAC**
  - PBKDF2-SHA256 password hashing (600,000 iterations)
  - Expiring JWT access tokens with server-side logout revocation (`RevokedToken`) and `token_version` invalidation
  - Strict server-enforced Role-Based Access Control (`admin`, `faculty`, `student`)
  - Rate-limited authentication routes, strict CORS allowlist, input validation, and HTTP security headers (CSP, `X-Frame-Options`, `X-Content-Type-Options`)
  - Token-based password reset flow and safe `flask init-admin` CLI bootstrap (zero hardcoded default credentials)
- **Three Role-Based Portals**
  - **Admin Portal:** Live analytics & activity logs, student & faculty CRUD, department & course management (with prerequisites), enrollment, conflict-checked timetable scheduling, notifications, user account management, and landing page CMS.
  - **Faculty Portal:** Assigned courses, enrolled student rosters, bulk attendance marking & percentage reports, assignment creation & submission grading, examination scheduling, marks entry (auto-grade & grade points), result publication, PDF circular uploads, timetable, and notifications.
  - **Student Portal:** Profile summary, live GPA & attendance health, enrolled courses, attendance history, assignment submission & feedback tracking, published exam results, weekly timetable, and notifications.
- **Database & Migrations**
  - 16 normalized SQLAlchemy models with foreign keys, unique constraints, indexes, and timestamps
  - Flask-Migrate / Alembic migrations stored in `database/migrations/`
  - Backward-compatible support for existing `examination_results` and `student_results` tables
- **Contributor-Ready Engineering**
  - Modular Flask Blueprints and service layer
  - Automated Pytest suite running on an isolated in-memory test database
  - Ruff linting, JavaScript syntax validation, GitHub Actions CI, Dependabot, and Docker Compose setup

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | HTML5, CSS3 (Unified Design System), Vanilla JavaScript (ES6+), XSS-safe rendering |
| **Backend** | Python 3.12+, Flask 3, Blueprints, Flask-Limiter, Flask-Cors, PyJWT |
| **Database** | SQLAlchemy 2, Flask-Migrate / Alembic, SQLite (dev/test), PostgreSQL (production) |
| **Testing & QA** | Pytest, Flask Test Client, Ruff, Node.js `--check` |
| **DevOps & Hosting** | GitHub Actions CI, Dependabot, Docker / Docker Compose, Gunicorn, Vercel |

---

## Architecture Overview

```mermaid
flowchart TD
    UI["Frontend (HTML5 / CSS3 / Vanilla JS)"] --> API["REST API Blueprints (/api/*)"]
    API --> AUTH["JWT Auth, Revocation & RBAC Middleware"]
    AUTH --> SVC["Validation & Business Logic Services"]
    SVC --> ORM["SQLAlchemy ORM + Alembic Migrations"]
    ORM --> DB[("PostgreSQL / SQLite")]
```

Detailed diagrams and module docs are available in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and [`docs/DATABASE_SCHEMA.md`](docs/DATABASE_SCHEMA.md).

---

## Screenshots

> Add updated screenshots of the Landing Page, Admin Analytics Dashboard, Faculty Attendance/Grading Portal, and Student Portal to `docs/screenshots/` and embed them here.

---

## Quick Start (Local Development)

### 1. Clone and create a virtual environment

```bash
git clone https://github.com/sourasish-2006/University-Management-System.git
cd University-Management-System
python -m venv .venv
```

Activate the virtual environment:

- **Windows (PowerShell):** `.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

### 2. Install dependencies

```bash
pip install -r requirements.txt -r requirements-dev.txt
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

Generate strong secrets for `SECRET_KEY` and `JWT_SECRET_KEY` when deploying:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

### 4. Apply database migrations

```bash
# Windows PowerShell: $env:FLASK_APP="backend.python_service.app:app"
export FLASK_APP=backend.python_service.app:app
flask db upgrade --directory database/migrations
```

### 5. Create your first Administrator account

```bash
flask init-admin
```

*(Optional local dev only)* Seed sample department, course, faculty, and student accounts:

```bash
flask seed-demo --confirm
```

### 6. Run the application

```bash
python backend/python_service/app.py
```

Open `http://127.0.0.1:5000` in your browser. In local development, Flask serves both the REST API (`/api/*`) and the frontend portals (`home.html`, `login.html`, `admin.html`, `faculty.html`, `student.html`).

---

## Running with Docker Compose (PostgreSQL)

```bash
docker compose up --build
```

The container automatically applies Alembic migrations before launching Gunicorn on `http://localhost:5000`. Create an admin inside the running container:

```bash
docker compose exec web flask init-admin
```

---

## Testing & Linting

```bash
# Run automated backend & security tests (uses isolated in-memory DB)
pytest -v

# Run Python linter
ruff check backend api

# Verify JavaScript syntax
node --check frontend/js/auth.js
```

---

## Deployment

### Vercel

1. Connect the repository to Vercel (`vercel.json` routes `/api/*` to `api/index.py` and serves static assets from `frontend/`).
2. Provision a managed PostgreSQL database (Vercel's filesystem is read-only outside ephemeral `/tmp`).
3. Configure environment variables in Vercel Project Settings:
   - `APP_ENV=production`
   - `DATABASE_URL=postgresql://...`
   - `SECRET_KEY` (≥ 32 chars)
   - `JWT_SECRET_KEY` (≥ 32 chars)
   - `CORS_ORIGINS=https://your-deployment-domain.vercel.app`
   - `AUTO_CREATE_TABLES=false`
4. Run `flask db upgrade --directory database/migrations` against your production database and run `flask init-admin`.

---

## Documentation Index

- [`docs/PROJECT_AUDIT.md`](docs/PROJECT_AUDIT.md) — Pre-upgrade repository audit
- [`docs/SECURITY_AUDIT.md`](docs/SECURITY_AUDIT.md) — Security findings and hardening report
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — System architecture and data flow
- [`docs/DATABASE_SCHEMA.md`](docs/DATABASE_SCHEMA.md) — Models, constraints, and Mermaid ER diagram
- [`docs/API_DOCUMENTATION.md`](docs/API_DOCUMENTATION.md) — Complete REST API reference
- [`docs/DEVELOPMENT_SETUP.md`](docs/DEVELOPMENT_SETUP.md) — Detailed contributor setup guide
- [`docs/ROADMAP.md`](docs/ROADMAP.md) — Six-stage development roadmap
- [`docs/WOC_ISSUE_ROADMAP.md`](docs/WOC_ISSUE_ROADMAP.md) — 28 curated Winter of Code 2027 issue proposals

---

## Contributing

Contributions are welcome! Please read [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) before opening a pull request. Security issues should be reported privately following [`SECURITY.md`](SECURITY.md).

---

## Maintainer

**Sourasish Samadder**  
GitHub: https://github.com/sourasish-2006

## License

This project is licensed under the [MIT License](LICENSE).
