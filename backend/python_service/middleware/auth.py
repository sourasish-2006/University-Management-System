"""JWT authentication, revocation, and server-side RBAC middleware."""

import logging
import uuid
from datetime import UTC, datetime, timedelta
from functools import wraps

import jwt
from flask import current_app, g, jsonify, request

from backend.python_service.extensions import db
from backend.python_service.models import ActivityLog, RevokedToken, User, utcnow

logger = logging.getLogger(__name__)


def create_access_token(user: User) -> tuple[str, int]:
    """Create a signed JWT access token bound to the user's current token_version."""
    ttl_minutes = current_app.config.get("JWT_ACCESS_TOKEN_MINUTES", 60)
    now = datetime.now(UTC)
    expires_at = now + timedelta(minutes=ttl_minutes)

    payload = {
        "sub": str(user.id),
        "username": user.username,
        "role": user.role,
        "tv": user.token_version or 1,
        "jti": uuid.uuid4().hex,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(
        payload,
        current_app.config["JWT_SECRET_KEY"],
        algorithm=current_app.config.get("JWT_ALGORITHM", "HS256"),
    )
    return token, ttl_minutes * 60


def decode_token(token: str) -> dict:
    """Decode and verify a JWT access token."""
    return jwt.decode(
        token,
        current_app.config["JWT_SECRET_KEY"],
        algorithms=[current_app.config.get("JWT_ALGORITHM", "HS256")],
    )


def revoke_token(jti: str, exp_timestamp: int | None, user_id: int | None = None) -> None:
    """Persist a revoked token identifier so logout takes effect immediately server-side."""
    if not jti:
        return
    if RevokedToken.query.filter_by(jti=jti).first():
        return
    if exp_timestamp:
        expires_at = datetime.fromtimestamp(exp_timestamp, tz=UTC).replace(tzinfo=None)
    else:
        expires_at = utcnow() + timedelta(hours=1)
    db.session.add(RevokedToken(jti=jti, user_id=user_id, expires_at=expires_at))
    db.session.commit()


def _extract_bearer_token() -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header:
        return None
    parts = auth_header.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    token = parts[1].strip()
    return token or None


def resolve_authenticated_user() -> tuple[User | None, dict | None, tuple[dict, int] | None]:
    """Verify Bearer JWT, check revocation and token_version, return server-loaded User."""
    token = _extract_bearer_token()
    if not token:
        return None, None, ({"error": "Authentication required", "code": "AUTH_REQUIRED"}, 401)

    try:
        payload = decode_token(token)
    except jwt.ExpiredSignatureError:
        return None, None, ({"error": "Session expired. Please sign in again.", "code": "TOKEN_EXPIRED"}, 401)
    except jwt.InvalidTokenError:
        return None, None, ({"error": "Invalid authentication token", "code": "INVALID_TOKEN"}, 401)

    jti = payload.get("jti")
    if jti and RevokedToken.query.filter_by(jti=jti).first():
        return None, None, ({"error": "Token has been revoked", "code": "TOKEN_REVOKED"}, 401)

    sub = payload.get("sub")
    if not sub or not str(sub).isdigit():
        return None, None, ({"error": "Invalid token subject", "code": "INVALID_TOKEN"}, 401)

    user = db.session.get(User, int(sub))
    if not user or not user.is_active:
        return None, None, ({"error": "Account not found or inactive", "code": "ACCOUNT_INACTIVE"}, 401)

    if (user.token_version or 1) != payload.get("tv"):
        return (
            None,
            None,
            (
                {"error": "Session invalidated. Please sign in again.", "code": "SESSION_INVALIDATED"},
                401,
            ),
        )

    return user, payload, None


def require_auth(fn):
    """Require any authenticated active user."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        user, payload, error = resolve_authenticated_user()
        if error:
            body, status = error
            return jsonify(body), status
        g.current_user = user
        g.jwt_payload = payload
        return fn(*args, **kwargs)

    return wrapper


def require_role(*allowed_roles: str):
    """Require authenticated user whose server-stored role matches one of allowed_roles."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user, payload, error = resolve_authenticated_user()
            if error:
                body, status = error
                return jsonify(body), status
            if user.role not in allowed_roles:
                return (
                    jsonify(
                        {
                            "error": "Forbidden: insufficient permissions for this resource",
                            "code": "FORBIDDEN",
                        }
                    ),
                    403,
                )
            g.current_user = user
            g.jwt_payload = payload
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def log_activity(
    action: str,
    entity_type: str,
    entity_id: int | None = None,
    details: str | None = None,
    actor_id: int | None = None,
) -> None:
    """Record an administrative or academic audit event without breaking the main transaction."""
    try:
        resolved_actor = actor_id
        if resolved_actor is None and getattr(g, "current_user", None):
            resolved_actor = g.current_user.id
        entry = ActivityLog(
            actor_id=resolved_actor,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=(details or "")[:255] or None,
        )
        db.session.add(entry)
    except Exception as exc:
        # Audit logging must never mask the primary operation result.
        logger.warning("Failed to write activity log (%s): %s", action, exc)
