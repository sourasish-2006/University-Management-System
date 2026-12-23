"""Authentication, profile, and password management blueprint."""

import hashlib
import secrets
from datetime import timedelta

from flask import Blueprint, current_app, g, jsonify

from backend.python_service.extensions import db, limiter
from backend.python_service.middleware.auth import (
    create_access_token,
    log_activity,
    require_auth,
    revoke_token,
)
from backend.python_service.models import Department, Student, User, utcnow
from backend.python_service.schemas.validators import (
    ValidationError,
    get_json_body,
    optional_int,
    optional_str,
    require_str,
    validate_email,
    validate_password,
    validate_username,
)

auth_bp = Blueprint("auth", __name__)


def _hash_reset_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _perform_login():
    data = get_json_body()
    username = require_str(data, "username", min_len=1, max_len=64)
    password = require_str(data, "password", min_len=1, max_len=128)
    expected_role = optional_str(data, "role", max_len=20)

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid credentials", "code": "INVALID_CREDENTIALS"}), 401

    if not user.is_active:
        return jsonify({"error": "This account has been deactivated.", "code": "ACCOUNT_INACTIVE"}), 403

    if expected_role and user.role != expected_role.lower():
        return (
            jsonify(
                {
                    "error": f"Access denied: account is not authorized for the {expected_role} portal.",
                    "code": "ROLE_MISMATCH",
                }
            ),
            403,
        )

    token, expires_in = create_access_token(user)
    log_activity("LOGIN", "user", user.id, f"{user.username} signed in", actor_id=user.id)
    db.session.commit()

    return (
        jsonify(
            {
                "message": "Login successful",
                "access_token": token,
                "token_type": "Bearer",
                "expires_in": expires_in,
                "user": user.to_dict(include_profiles=True),
            }
        ),
        200,
    )


@auth_bp.route("/api/auth/login", methods=["POST"])
@limiter.limit("10 per minute")
def auth_login():
    return _perform_login()


@auth_bp.route("/api/login", methods=["POST"])
@limiter.limit("10 per minute")
def legacy_login():
    """Backward-compatible login route now issuing a signed JWT token."""
    return _perform_login()


@auth_bp.route("/api/auth/register", methods=["POST"])
@limiter.limit("5 per minute")
def register_student():
    """Public self-registration strictly scoped to student accounts with linked Student profile."""
    data = get_json_body()

    requested_role = optional_str(data, "role", max_len=20)
    if requested_role and requested_role.lower() != "student":
        return (
            jsonify(
                {
                    "error": (
                        "Self-registration is available for student accounts only. "
                        "Faculty and admin accounts must be created by an administrator."
                    ),
                    "code": "FORBIDDEN_ROLE",
                }
            ),
            403,
        )

    username = validate_username(require_str(data, "username", min_len=3, max_len=64))
    password = validate_password(require_str(data, "password", min_len=8, max_len=128))
    full_name = require_str(data, "full_name", min_len=2, max_len=120)
    email = validate_email(require_str(data, "email", min_len=3, max_len=120))
    registration_number = optional_str(data, "registration_number", max_len=50)
    department_id = optional_int(data, "department_id", min_val=1)
    program = optional_str(data, "program", max_len=100)
    semester = optional_int(data, "semester", min_val=1, max_val=12) or 1
    phone = optional_str(data, "phone", max_len=30)

    if User.query.filter_by(username=username).first():
        return jsonify({"error": "Username is already taken.", "code": "CONFLICT"}), 409
    if email and User.query.filter_by(email=email).first():
        return jsonify({"error": "Email is already registered.", "code": "CONFLICT"}), 409
    if registration_number and Student.query.filter_by(registration_number=registration_number).first():
        return jsonify({"error": "Registration number is already in use.", "code": "CONFLICT"}), 409
    if department_id is not None and not db.session.get(Department, department_id):
        raise ValidationError("Selected department does not exist.", "department_id")

    user = User(
        username=username,
        email=email,
        full_name=full_name,
        role="student",
        is_active=True,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    final_reg_no = registration_number or f"UOS-{utcnow().year}-{user.id:04d}"
    if Student.query.filter_by(registration_number=final_reg_no).first():
        final_reg_no = f"UOS-{utcnow().year}-{user.id:04d}-{secrets.token_hex(2).upper()}"

    student = Student(
        user_id=user.id,
        registration_number=final_reg_no,
        department_id=department_id,
        program=program,
        semester=semester,
        admission_year=utcnow().year,
        phone=phone,
        status="active",
    )
    db.session.add(student)
    db.session.flush()

    token, expires_in = create_access_token(user)
    log_activity(
        "REGISTER_STUDENT",
        "student",
        student.id,
        f"New student registered: {user.username} ({final_reg_no})",
        actor_id=user.id,
    )
    db.session.commit()

    return (
        jsonify(
            {
                "message": "Account created successfully",
                "access_token": token,
                "token_type": "Bearer",
                "expires_in": expires_in,
                "user": user.to_dict(include_profiles=True),
                "student_profile": student.to_dict(),
            }
        ),
        201,
    )


@auth_bp.route("/api/auth/logout", methods=["POST"])
@require_auth
def logout():
    payload = g.jwt_payload
    revoke_token(payload.get("jti"), payload.get("exp"), user_id=g.current_user.id)
    log_activity("LOGOUT", "user", g.current_user.id, f"{g.current_user.username} signed out")
    db.session.commit()
    return jsonify({"message": "Logged out successfully"}), 200


@auth_bp.route("/api/auth/me", methods=["GET"])
@require_auth
def get_me():
    user = g.current_user
    data = user.to_dict(include_profiles=True)
    if user.student_profile:
        data["student_profile"] = user.student_profile.to_dict()
    if user.faculty_profile:
        data["faculty_profile"] = user.faculty_profile.to_dict()
    return jsonify({"user": data}), 200


def _update_authenticated_profile(require_current_for_password: bool = True):
    user = g.current_user
    data = get_json_body()

    # Never allow clients to modify another user or escalate role.
    if "role" in data or "is_active" in data:
        raise ValidationError("Role and account status cannot be self-modified.")

    changed = False
    new_username = optional_str(data, "new_username", max_len=64) or optional_str(
        data, "username", max_len=64
    )
    if new_username and new_username != user.username:
        validated = validate_username(new_username, "new_username")
        existing = User.query.filter_by(username=validated).first()
        if existing and existing.id != user.id:
            return jsonify({"error": "Username already taken", "code": "CONFLICT"}), 409
        user.username = validated
        changed = True

    if "email" in data:
        validated_email = validate_email(optional_str(data, "email", max_len=120))
        if validated_email and validated_email != user.email:
            existing = User.query.filter_by(email=validated_email).first()
            if existing and existing.id != user.id:
                return jsonify({"error": "Email already in use", "code": "CONFLICT"}), 409
        user.email = validated_email
        changed = True

    if "full_name" in data:
        user.full_name = optional_str(data, "full_name", max_len=120)
        changed = True

    new_password = optional_str(data, "new_password", max_len=128)
    if new_password:
        if require_current_for_password:
            current_pw = require_str(data, "current_password", min_len=1, max_len=128)
            if not user.check_password(current_pw):
                return (
                    jsonify(
                        {
                            "error": "Current password is incorrect.",
                            "code": "INVALID_CURRENT_PASSWORD",
                        }
                    ),
                    401,
                )
        user.set_password(validate_password(new_password, "new_password"))
        user.bump_token_version()
        changed = True

    if not changed:
        raise ValidationError("No profile changes were provided.")

    log_activity("UPDATE_PROFILE", "user", user.id, f"{user.username} updated profile")
    db.session.commit()

    response = {
        "message": "Profile updated successfully",
        "user": user.to_dict(include_profiles=True),
    }
    if new_password:
        token, expires_in = create_access_token(user)
        response["access_token"] = token
        response["expires_in"] = expires_in
    return jsonify(response), 200


@auth_bp.route("/api/auth/me", methods=["PUT", "PATCH"])
@require_auth
def update_me():
    return _update_authenticated_profile(require_current_for_password=True)


@auth_bp.route("/api/user/update", methods=["POST"])
@require_auth
def legacy_update_user():
    """Backward-compatible profile update bound strictly to the authenticated user."""
    return _update_authenticated_profile(require_current_for_password=True)


@auth_bp.route("/api/auth/change-password", methods=["POST"])
@require_auth
@limiter.limit("10 per minute")
def change_password():
    user = g.current_user
    data = get_json_body()
    current_pw = require_str(data, "current_password", min_len=1, max_len=128)
    new_pw = validate_password(require_str(data, "new_password", min_len=1, max_len=128), "new_password")

    if not user.check_password(current_pw):
        return jsonify({"error": "Current password is incorrect.", "code": "INVALID_CURRENT_PASSWORD"}), 401
    if current_pw == new_pw:
        raise ValidationError("New password must differ from the current password.", "new_password")

    user.set_password(new_pw)
    user.bump_token_version()
    log_activity("CHANGE_PASSWORD", "user", user.id, "Password changed")
    db.session.commit()

    token, expires_in = create_access_token(user)
    return (
        jsonify(
            {
                "message": "Password changed successfully. Previous sessions have been invalidated.",
                "access_token": token,
                "expires_in": expires_in,
            }
        ),
        200,
    )


@auth_bp.route("/api/auth/forgot-password", methods=["POST"])
@limiter.limit("5 per minute")
def request_password_reset():
    """Issue a single-use hashed reset token without disclosing whether the account exists."""
    data = get_json_body()
    identifier = require_str(data, "username", min_len=1, max_len=120)

    user = User.query.filter(
        (User.username == identifier) | (User.email == identifier.lower())
    ).first()

    generic_response = {
        "message": (
            "If an eligible account matches those details, a password reset instruction "
            "has been generated. Contact your university administrator if email delivery "
            "is not configured."
        )
    }

    if user and user.is_active:
        raw_token = secrets.token_urlsafe(32)
        ttl_minutes = current_app.config.get("PASSWORD_RESET_TOKEN_MINUTES", 30)
        user.reset_token_hash = _hash_reset_token(raw_token)
        user.reset_token_expires_at = utcnow() + timedelta(minutes=ttl_minutes)
        log_activity("PASSWORD_RESET_REQUESTED", "user", user.id, "Reset token issued", actor_id=user.id)
        db.session.commit()

        # Only expose reset token in explicitly opted-in dev/test environments.
        if current_app.config.get("ALLOW_DEV_PASSWORD_RESET_TOKEN"):
            generic_response["dev_reset_token"] = raw_token

    return jsonify(generic_response), 200


@auth_bp.route("/api/auth/reset-password", methods=["POST"])
@limiter.limit("5 per minute")
def confirm_password_reset():
    data = get_json_body()
    raw_token = require_str(data, "token", min_len=16, max_len=200)
    new_pw = validate_password(require_str(data, "new_password", min_len=1, max_len=128), "new_password")

    token_hash = _hash_reset_token(raw_token)
    user = User.query.filter_by(reset_token_hash=token_hash).first()
    if not user or not user.reset_token_expires_at or user.reset_token_expires_at < utcnow():
        return (
            jsonify(
                {
                    "error": "Invalid or expired password reset token.",
                    "code": "INVALID_RESET_TOKEN",
                }
            ),
            400,
        )

    user.set_password(new_pw)
    user.reset_token_hash = None
    user.reset_token_expires_at = None
    user.bump_token_version()
    log_activity("PASSWORD_RESET_COMPLETED", "user", user.id, "Password reset with token", actor_id=user.id)
    db.session.commit()
    return jsonify({"message": "Password reset successfully. Please sign in with your new password."}), 200


@auth_bp.route("/api/user/forgot-password", methods=["POST"])
@limiter.limit("5 per minute")
def legacy_forgot_password_blocked():
    """Deprecated insecure unauthenticated reset endpoint explicitly disabled."""
    return (
        jsonify(
            {
                "error": (
                    "Direct password reset without verification has been disabled for security. "
                    "Use POST /api/auth/forgot-password with a verified reset token."
                ),
                "code": "ENDPOINT_DEPRECATED",
            }
        ),
        410,
    )
