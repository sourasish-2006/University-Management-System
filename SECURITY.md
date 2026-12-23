# Security Policy

## Supported Versions

| Version | Supported |
|---|---|
| `2.x` (current `woc-2027-upgrade` / upcoming release) | Yes |
| `1.x` (legacy monolith) | No — please upgrade to `2.x` |

## Reporting a Vulnerability

If you discover a security vulnerability in UniversityOS, **please do not open a public GitHub issue**.

Instead, please report it privately using one of the following methods:

1. **GitHub Private Vulnerability Reporting** (Security → Advisories → Report a vulnerability) on https://github.com/sourasish-2006/University-Management-System, or
2. Contact the maintainer **Sourasish Samadder** ([@sourasish-2006](https://github.com/sourasish-2006)) privately so the issue can be investigated before public disclosure.

Please include:
- Description of the vulnerability and potential impact.
- Minimal reproduction steps or proof-of-concept.
- Affected endpoint(s) or file(s).
- Suggested fix (if available).

## Security Best Practices for Deployments

- Set `APP_ENV=production` and `AUTO_CREATE_TABLES=false`.
- Provide strong, unique random values (≥ 32 chars) for both `SECRET_KEY` and `JWT_SECRET_KEY`.
- Configure `CORS_ORIGINS` to explicit HTTPS origins (never `*`).
- Use PostgreSQL (not ephemeral SQLite) in production and apply migrations via `flask db upgrade --directory database/migrations`.
- Provision the first administrator exclusively through `flask init-admin`.
- Never run `flask seed-demo` in production.
- Never commit `.env` files, API keys, tokens, or database dumps.
