"""Register all UniversityOS Flask blueprints."""

from flask import Flask

from backend.python_service.routes.admin import admin_bp
from backend.python_service.routes.analytics import analytics_bp
from backend.python_service.routes.assignments import assignments_bp
from backend.python_service.routes.attendance import attendance_bp
from backend.python_service.routes.auth import auth_bp
from backend.python_service.routes.cms import cms_bp
from backend.python_service.routes.courses import courses_bp
from backend.python_service.routes.departments import departments_bp
from backend.python_service.routes.examinations import examinations_bp
from backend.python_service.routes.faculty import faculty_bp
from backend.python_service.routes.health import health_bp
from backend.python_service.routes.notifications import notifications_bp
from backend.python_service.routes.students import students_bp
from backend.python_service.routes.timetable import timetable_bp


def register_blueprints(app: Flask) -> None:
    for bp in (
        health_bp,
        auth_bp,
        admin_bp,
        departments_bp,
        courses_bp,
        students_bp,
        faculty_bp,
        attendance_bp,
        assignments_bp,
        examinations_bp,
        timetable_bp,
        notifications_bp,
        cms_bp,
        analytics_bp,
    ):
        app.register_blueprint(bp)
