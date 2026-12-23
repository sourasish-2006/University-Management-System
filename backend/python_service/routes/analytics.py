"""Public platform stats and admin analytics blueprint."""

from flask import Blueprint, jsonify

from backend.python_service.middleware.auth import require_role
from backend.python_service.services.analytics_service import (
    get_admin_analytics,
    get_public_platform_stats,
)

analytics_bp = Blueprint("analytics", __name__)


@analytics_bp.route("/api/public/stats", methods=["GET"])
def public_stats():
    return jsonify(get_public_platform_stats()), 200


@analytics_bp.route("/api/analytics/overview", methods=["GET"])
@require_role("admin")
def admin_analytics_overview():
    return jsonify(get_admin_analytics()), 200
