"""Health check blueprint."""

from flask import Blueprint, current_app, jsonify
from sqlalchemy import text

from backend.python_service.extensions import db

health_bp = Blueprint("health", __name__)


@health_bp.route("/api/health", methods=["GET"])
def health_check():
    db_status = "ok"
    status_code = 200
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"
        status_code = 503

    return (
        jsonify(
            {
                "status": "healthy" if db_status == "ok" else "degraded",
                "service": current_app.config.get("APP_NAME", "UniversityOS"),
                "version": current_app.config.get("API_VERSION", "2.0.0"),
                "database": db_status,
            }
        ),
        status_code,
    )
