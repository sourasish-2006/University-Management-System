"""Administrator user management and activity log blueprint."""

from flask import Blueprint, g, jsonify, request

from backend.python_service.extensions import db
from backend.python_service.middleware.auth import log_activity, require_role
from backend.python_service.models import VALID_ROLES, ActivityLog, User
from backend.python_service.schemas.validators import (
    ValidationError,
    get_json_body,
    paginate_query,
    parse_pagination,
    require_str,
    validate_password,
)

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/api/admin/users", methods=["GET"])
@require_role("admin")
def list_users():
    page, per_page = parse_pagination(request.args)
    role = (request.args.get("role") or "").strip().lower()
    search = (request.args.get("search") or "").strip()

    query = User.query
    if role:
        if role not in VALID_ROLES:
            raise ValidationError(f"Invalid role filter. Choose from: {', '.join(VALID_ROLES)}.", "role")
        query = query.filter_by(role=role)
    if search:
        like = f"%{search}%"
        query = query.filter(
            (User.username.ilike(like))
            | (User.full_name.ilike(like))
            | (User.email.ilike(like))
        )

    query = query.order_by(User.created_at.desc())
    return jsonify(paginate_query(query, page, per_page, lambda u: u.to_dict(include_profiles=True))), 200


@admin_bp.route("/api/admin/users/<int:user_id>/status", methods=["PATCH"])
@require_role("admin")
def toggle_user_status(user_id: int):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found", "code": "NOT_FOUND"}), 404
    if user.id == g.current_user.id:
        raise ValidationError("You cannot deactivate your own administrator account.")

    data = get_json_body()
    is_active = data.get("is_active")
    if not isinstance(is_active, bool):
        raise ValidationError("'is_active' must be a boolean.", "is_active")

    user.is_active = is_active
    if not is_active:
        user.bump_token_version()
    log_activity(
        "USER_STATUS_CHANGED",
        "user",
        user.id,
        f"Set {user.username} active={is_active}",
    )
    db.session.commit()
    return jsonify({"message": "User status updated", "user": user.to_dict(include_profiles=True)}), 200


@admin_bp.route("/api/admin/users/<int:user_id>/reset-password", methods=["POST"])
@require_role("admin")
def admin_reset_password(user_id: int):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found", "code": "NOT_FOUND"}), 404

    data = get_json_body()
    new_password = validate_password(
        require_str(data, "new_password", min_len=8, max_len=128), "new_password"
    )
    user.set_password(new_password)
    user.bump_token_version()
    log_activity("ADMIN_RESET_PASSWORD", "user", user.id, f"Password reset for {user.username}")
    db.session.commit()
    return jsonify({"message": f"Password reset for {user.username}"}), 200


@admin_bp.route("/api/admin/users/<int:user_id>", methods=["DELETE"])
@require_role("admin")
def delete_user(user_id: int):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found", "code": "NOT_FOUND"}), 404
    if user.id == g.current_user.id:
        raise ValidationError("You cannot delete your own administrator account.")

    username = user.username
    db.session.delete(user)
    log_activity("DELETE_USER", "user", user_id, f"Deleted user {username}")
    db.session.commit()
    return jsonify({"message": "User deleted successfully"}), 200


@admin_bp.route("/api/admin/activity", methods=["GET"])
@require_role("admin")
def list_activity_logs():
    page, per_page = parse_pagination(request.args, default_per_page=25)
    query = ActivityLog.query.order_by(ActivityLog.created_at.desc())
    return jsonify(paginate_query(query, page, per_page)), 200
