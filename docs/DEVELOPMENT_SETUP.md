# Development Setup Guide

This guide walks new contributors through setting up **UniversityOS** locally on Windows, macOS, or Linux.

## Prerequisites

- Python **3.12+** (tested on 3.12–3.14)
- Git
- Node.js **20+** *(optional, for JS syntax checks via `node --check`)*
- Docker Desktop *(optional, for PostgreSQL via Docker Compose)*

## Local SQLite Setup (Fastest)

### 1. Fork & Clone

```bash
git clone https://github.com/<your-username>/University-Management-System.git
cd University-Management-System
```

### 2. Virtual Environment & Dependencies

```bash
python -m venv .venv
```

- **Windows PowerShell:** `.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt -r requirements-dev.txt
```

### 3. Environment File

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Defaults in `.env.example` configure SQLite at `database/ums.db` and `APP_ENV=development`.

### 4. Apply Database Migrations

Set `FLASK_APP`:

- **Windows PowerShell:** `$env:FLASK_APP="backend.python_service.app:app"`
- **macOS / Linux:** `export FLASK_APP=backend.python_service.app:app`

Run:

```bash
flask db upgrade --directory database/migrations
```

### 5. Create an Admin Account

```bash
flask init-admin
```

*(Optional dev-only sample data)*:

```bash
flask seed-demo --confirm
```

### 6. Start the Server

```bash
python backend/python_service/app.py
```

Visit `http://127.0.0.1:5000`. Flask serves both the REST API and the frontend HTML/CSS/JS pages.

## Docker Compose Setup (PostgreSQL)

```bash
docker compose up --build
docker compose exec web flask init-admin
```

## Running Tests & Quality Checks

```bash
pytest -v
ruff check backend api
```

Check JavaScript syntax:

```bash
node --check frontend/js/auth.js
node --check frontend/js/home.js
node --check frontend/js/login.js
node --check frontend/js/admin.js
node --check frontend/js/admin_cms.js
node --check frontend/js/faculty.js
node --check frontend/js/student.js
```

## Common Troubleshooting

- **`flask` command not found:** Run `python -m flask ...` using your activated `.venv`.
- **Database schema mismatch with old `ums.db`:** Back up `database/ums.db`, delete or rename it, and run `flask db upgrade --directory database/migrations`.
- **CORS error on another port:** Add your frontend origin (e.g., `http://localhost:5500`) to `CORS_ORIGINS` in `.env` and restart Flask.
