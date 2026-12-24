"""UniversityOS Flask application factory, CLI commands, and WSGI entry point."""

import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from dotenv import load_dotenv  # noqa: E402
from flask import Flask, send_from_directory  # noqa: E402

load_dotenv(BASE_DIR / ".env")

from backend.python_service.config import get_config  # noqa: E402
from backend.python_service.extensions import cors, db, limiter, migrate  # noqa: E402
from backend.python_service.middleware.errors import (  # noqa: E402
    register_error_handlers,
    register_security_headers,
)
from backend.python_service.models import (  # noqa: E402, F401
    Course,
    Department,
    Enrollment,
    Faculty,
    LandingPageItem,
    LandingPageSection,
    Notification,
    Student,
    User,
)
from backend.python_service.routes import register_blueprints  # noqa: E402
from backend.python_service.schemas.validators import (  # noqa: E402
    ValidationError,
    validate_email,
    validate_password,
    validate_username,
)


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure a UniversityOS Flask application instance."""
    config_cls = get_config(config_name)
    if hasattr(config_cls, "validate"):
        config_cls.validate()

    flask_app = Flask(__name__)
    flask_app.config.from_object(config_cls)

    db.init_app(flask_app)
    migrations_dir = str(BASE_DIR / "database" / "migrations")
    migrate.init_app(flask_app, db, directory=migrations_dir, render_as_batch=True)

    cors.init_app(
        flask_app,
        resources={r"/api/*": {"origins": flask_app.config["CORS_ORIGINS"]}},
        supports_credentials=False,
        allow_headers=["Content-Type", "Authorization"],
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    )
    limiter.init_app(flask_app)

    register_blueprints(flask_app)
    _register_frontend_routes(flask_app)
    register_error_handlers(flask_app)
    register_security_headers(flask_app)
    _register_cli(flask_app)

    if flask_app.config.get("AUTO_CREATE_TABLES"):
        with flask_app.app_context():
            db.create_all()

    return flask_app


def _register_frontend_routes(flask_app: Flask) -> None:
    """Serve static frontend assets locally so a single server runs the full app."""
    if os.environ.get("VERCEL") == "1":
        return
    frontend_dir = BASE_DIR / "frontend"
    html_dir = frontend_dir / "html"

    @flask_app.route("/")
    def serve_home():
        return send_from_directory(str(html_dir), "home.html")

    @flask_app.route("/favicon.ico")
    def serve_favicon():
        return ("", 204)

    @flask_app.route("/<path:page>.html")
    def serve_html_page(page: str):
        return send_from_directory(str(html_dir), f"{page}.html")

    @flask_app.route("/<any(css,js,assets):folder>/<path:filename>")
    def serve_static_asset(folder: str, filename: str):
        return send_from_directory(str(frontend_dir / folder), filename)


def _register_cli(flask_app: Flask) -> None:
    if os.environ.get("VERCEL") == "1":
        return
    import click

    @flask_app.cli.command("init-admin")
    @click.option("--username", envvar="ADMIN_USERNAME", prompt=True)
    @click.option("--email", envvar="ADMIN_EMAIL", default="", prompt=False)
    @click.option("--full-name", envvar="ADMIN_FULL_NAME", default="System Administrator")
    @click.option(
        "--password",
        envvar="ADMIN_PASSWORD",
        prompt=True,
        hide_input=True,
        confirmation_prompt=True,
        help="Minimum 8 chars with letters and numbers.",
    )
    def init_admin(username: str, email: str, full_name: str, password: str) -> None:
        """Safely create an administrator account with no hardcoded default password."""
        try:
            clean_username = validate_username(username)
            clean_email = validate_email(email or None)
            clean_password = validate_password(password)
        except ValidationError as exc:
            raise click.ClickException(exc.message) from None

        if User.query.filter_by(username=clean_username).first():
            raise click.ClickException(f"User '{clean_username}' already exists.")
        if clean_email and User.query.filter_by(email=clean_email).first():
            raise click.ClickException(f"Email '{clean_email}' is already in use.")

        admin = User(
            username=clean_username,
            email=clean_email,
            full_name=full_name.strip() or clean_username,
            role="admin",
            is_active=True,
        )
        admin.set_password(clean_password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Administrator '{clean_username}' created successfully.")

    @flask_app.cli.command("seed-demo")
    @click.option("--confirm", is_flag=True, help="Explicitly confirm seeding demo data.")
    @click.option(
        "--demo-password",
        envvar="DEMO_USER_PASSWORD",
        prompt=True,
        hide_input=True,
        help="Password assigned to newly created demo faculty/student accounts.",
    )
    def seed_demo(confirm: bool, demo_password: str) -> None:
        """Seed sample academic structure for local development ONLY (blocked in production)."""
        env = (os.environ.get("APP_ENV") or os.environ.get("FLASK_ENV") or "development").lower()
        if env == "production":
            raise click.ClickException("seed-demo is strictly disabled in production.")
        if not confirm:
            raise click.ClickException("Pass --confirm to acknowledge seeding development demo data.")

        try:
            clean_password = validate_password(demo_password)
        except ValidationError as exc:
            raise click.ClickException(exc.message) from None

        dept = Department.query.filter_by(code="CSE").first()
        if not dept:
            dept = Department(
                code="CSE",
                name="Computer Science & Engineering",
                head_of_department="Dr. Ada Lovelace",
                description="Algorithms, software systems, AI, and distributed computing.",
            )
            db.session.add(dept)
            db.session.flush()

        fac_user = User.query.filter_by(username="faculty_demo").first()
        if not fac_user:
            fac_user = User(
                username="faculty_demo",
                email="faculty.demo@universityos.local",
                full_name="Prof. Alan Turing",
                role="faculty",
            )
            fac_user.set_password(clean_password)
            db.session.add(fac_user)
            db.session.flush()
            faculty = Faculty(
                user_id=fac_user.id,
                employee_id="FAC-1001",
                department_id=dept.id,
                designation="Associate Professor",
                specialization="Algorithms & Computing",
                office_location="Block B - 204",
            )
            db.session.add(faculty)
            db.session.flush()
        else:
            faculty = fac_user.faculty_profile

        stu_user = User.query.filter_by(username="student_demo").first()
        if not stu_user:
            stu_user = User(
                username="student_demo",
                email="student.demo@universityos.local",
                full_name="Grace Hopper",
                role="student",
            )
            stu_user.set_password(clean_password)
            db.session.add(stu_user)
            db.session.flush()
            student = Student(
                user_id=stu_user.id,
                registration_number="UOS-2026-001",
                department_id=dept.id,
                program="B.Tech CSE",
                semester=4,
                admission_year=2024,
            )
            db.session.add(student)
            db.session.flush()
        else:
            student = stu_user.student_profile

        course = Course.query.filter_by(course_code="CS201").first()
        if not course:
            course = Course(
                course_code="CS201",
                title="Data Structures & Algorithms",
                description="Trees, graphs, hashing, and complexity analysis.",
                credits=4,
                semester=4,
                department_id=dept.id,
                faculty_id=faculty.id if faculty else None,
            )
            db.session.add(course)
            db.session.flush()

        if student and not Enrollment.query.filter_by(
            student_id=student.id, course_id=course.id, academic_term="2026-27-S1"
        ).first():
            db.session.add(
                Enrollment(student_id=student.id, course_id=course.id, academic_term="2026-27-S1")
            )

        if not Notification.query.filter_by(title="Welcome to UniversityOS").first():
            db.session.add(
                Notification(
                    title="Welcome to UniversityOS",
                    message="Academic term 2026-27-S1 is live. Review your timetable and courses.",
                    category="announcement",
                )
            )

        db.session.commit()
        click.echo("Development demo data seeded successfully.")


# Default WSGI app instance used by Vercel (api/index.py) and gunicorn.
app = create_app()


if __name__ == "__main__":
    host = os.environ.get("FLASK_HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    debug_flag = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(debug=debug_flag, host=host, port=port)
