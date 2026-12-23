"""Notifications and announcements blueprint."""

from flask import Blueprint, g, jsonify, request
from sqlalchemy import or_

from backend.python_service.extensions import db
from backend.python_service.middleware.auth import log_activity, require_auth, require_role
from backend.python_service.models import VALID_ROLES, Notification, User
from backend.python_service.schemas.validators import (
    VALID_NOTIFICATION_CATEGORIES,
    ValidationError,
    get_json_body,
    optional_int,
    optional_str,
    paginate_query,
    parse_pagination,
    require_choice,
    require_str,
    validate_url,
)

notifications_bp = Blueprint("notifications", __name__)


@notifications_bp.route("/api/notifications", methods=["GET"])
@require_auth
def list_notifications():
    page, per_page = parse_pagination(request.args, default_per_page=20)
    user = g.current_user
    category = (request.args.get("category") or "").strip()

    if user.role == "admin" and request.args.get("scope") == "all":
        query = Notification.query
    else:
        query = Notification.query.filter(
            or_(
                Notification.user_id == user.id,
                (Notification.user_id.is_(None) & (Notification.target_role == user.role)),
                (Notification.user_id.is_(None) & Notification.target_role.is_(None)),
            )
        )

    if category:
        query = query.filter_by(category=category)

    query = query.order_by(Notification.created_at.desc())
    return jsonify(paginate_query(query, page, per_page)), 200


@notifications_bp.route("/api/notifications", methods=["POST"])
@require_role("admin", "faculty")
def create_notification():
    data = get_json_body()
    title = require_str(data, "title", min_len=2, max_len=150)
    message = require_str(data, "message", min_len=2, max_len=2000)
    category = (
        require_choice(data, "category", VALID_NOTIFICATION_CATEGORIES)
        if data.get("category")
        else "announcement"
    )
    target_role = optional_str(data, "target_role", max_len=20)
    user_id = optional_int(data, "user_id", min_val=1)
    link = validate_url(optional_str(data, "link", max_len=255), "link", allow_hash=True)

    if target_role:
        target_role = target_role.lower()
        if target_role not in VALID_ROLES:
            raise ValidationError(f"Invalid target_role. Must be one of: {', '.join(VALID_ROLES)}.", "target_role")
    if user_id is not None and not db.session.get(User, user_id):
        raise ValidationError("Target user not found.", "user_id")

    notification = Notification(
        user_id=user_id,
        target_role=target_role if user_id is None else None,
        title=title,
        message=message,
        category=category,
        link=link,
        created_by_id=g.current_user.id,
    )
    db.session.add(notification)
    db.session.flush()
    log_activity("CREATE_NOTIFICATION", "notification", notification.id, title)
    db.session.commit()
    return jsonify({"message": "Notification sent", "notification": notification.to_dict()}), 201


@notifications_bp.route("/api/notifications/<int:notification_id>/read", methods=["PATCH", "POST"])
@require_auth
def mark_notification_read(notification_id: int):
    notification = db.session.get(Notification, notification_id)
    if not notification:
        return jsonify({"error": "Notification not found", "code": "NOT_FOUND"}), 404

    user = g.current_user
    if notification.user_id is not None and notification.user_id != user.id and user.role != "admin":
        return jsonify({"error": "Forbidden", "code": "FORBIDDEN"}), 403

    notification.is_read = True
    db.session.commit()
    return jsonify({"message": "Marked as read", "notification": notification.to_dict()}), 200


@notifications_bp.route("/api/notifications/<int:notification_id>", methods=["DELETE"])
@require_role("admin", "faculty")
def delete_notification(notification_id: int):
    notification = db.session.get(Notification, notification_id)
    if not notification:
        return jsonify({"error": "Notification not found", "code": "NOT_FOUND"}), 404

    if g.current_user.role == "faculty" and notification.created_by_id != g.current_user.id:
        return jsonify({"error": "Forbidden: you can only delete your own notifications", "code": "FORBIDDEN"}), 403

    db.session.delete(notification)
    log_activity("DELETE_NOTIFICATION", "notification", notification_id, f"Deleted notification #{notification_id}")
    db.session.commit()
    return jsonify({"message": "Notification deleted"}), 200
