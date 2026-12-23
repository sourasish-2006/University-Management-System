# Contributing to UniversityOS

Thank you for your interest in contributing to **UniversityOS**! Every contribution—code, tests, documentation, UI polish, or bug reports—helps build a better open-source university platform.

## 1. Fork & Clone

1. Fork the repository at https://github.com/sourasish-2006/University-Management-System.
2. Clone your fork locally:

```bash
git clone https://github.com/<your-username>/University-Management-System.git
cd University-Management-System
git remote add upstream https://github.com/sourasish-2006/University-Management-System.git
```

## 2. Set Up Your Development Environment

See [`docs/DEVELOPMENT_SETUP.md`](docs/DEVELOPMENT_SETUP.md) for OS-specific tips.

```bash
python -m venv .venv
source .venv/bin/activate   # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
export FLASK_APP=backend.python_service.app:app
flask db upgrade --directory database/migrations
```

## 3. Branching Strategy

Always create a descriptive feature or bugfix branch from the latest default branch:

```bash
git checkout -b feat/attendance-csv-export
# or: fix/timetable-timezone-check
# or: docs/update-api-examples
```

Never commit directly to `main`.

## 4. Coding Standards

- **Python:** Follow PEP 8 and pass `ruff check backend api`.
  - Keep routes thin; put reusable logic in `backend/python_service/services/`.
  - Validate every incoming JSON payload via `backend/python_service/schemas/validators.py`.
  - Never trust client-supplied `user_id` or `role` for authorization. Use `g.current_user` from `@require_auth` / `@require_role`.
  - Never commit secrets, `.env` files, or `.db` files.
- **Database:** Every schema change must include an Alembic migration (`flask db migrate --directory database/migrations -m "description"`).
- **Frontend:** Vanilla HTML5, CSS3, and ES6+ JS.
  - Reuse tokens/components from `frontend/css/design-system.css`.
  - Always escape dynamic strings with `UI.escapeHtml()` and validate URLs with `UI.safeUrl()`.
  - Avoid inline `onclick` handlers or inline `<script>` blocks (CSP compatibility).
  - Ensure all pages remain responsive on desktop, tablet, and mobile viewports.

## 5. Running Checks Before Opening a PR

```bash
pytest -v
ruff check backend api
node --check frontend/js/auth.js
```

Add or update Pytest tests for every backend bug fix or feature.

## 6. Commit Messages

Use clear, conventional commit messages:

- `feat: add CSV export for course attendance reports`
- `fix: handle empty prerequisite_ids list safely`
- `docs: clarify PostgreSQL migration command`
- `test: cover faculty cross-course authorization`

## 7. Opening a Pull Request

1. Push your branch to your fork.
2. Open a Pull Request describing:
   - What changed and why.
   - How to test your changes locally.
   - Screenshots for any UI changes.
   - Confirmation that tests and linting pass.
3. Link any related issue using `Closes #<issue-number>`.

## 8. Code Review Expectations

- Reviews focus on security, correctness, maintainability, and test coverage.
- Keep PRs focused and reasonably sized—small, clean PRs are reviewed fastest.
- Address reviewer feedback with follow-up commits rather than force-pushing during active review.
- Maintain respectful communication in line with our [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).
