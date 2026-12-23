"""Shared pytest fixtures using an isolated in-memory SQLite database."""

import pytest

from backend.python_service.app import create_app
from backend.python_service.extensions import db
from backend.python_service.models import (
    Course,
    Department,
    Enrollment,
    Faculty,
    Student,
    User,
)


@pytest.fixture()
def app():
    application = create_app("testing")
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def login_headers(client, username: str, password: str, role: str | None = None) -> dict:
    payload = {"username": username, "password": password}
    if role:
        payload["role"] = role
    res = client.post("/api/auth/login", json=payload)
    assert res.status_code == 200, res.get_json()
    token = res.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def seeded_env(app, client):
    """Populate realistic test fixtures inside the isolated in-memory database."""
    with app.app_context():
        admin = User(username="admin_test", email="admin@test.edu", full_name="Test Admin", role="admin")
        admin.set_password("AdminPass123")
        db.session.add(admin)

        dept = Department(code="CSE", name="Computer Science", head_of_department="Dr. Hopper")
        db.session.add(dept)
        db.session.flush()

        fac_user = User(username="prof_test", email="prof@test.edu", full_name="Prof Turing", role="faculty")
        fac_user.set_password("FacultyPass123")
        db.session.add(fac_user)
        db.session.flush()
        faculty = Faculty(
            user_id=fac_user.id,
            employee_id="FAC-01",
            department_id=dept.id,
            designation="Professor",
        )
        db.session.add(faculty)
        db.session.flush()

        stu_user = User(username="stu_alice", email="alice@test.edu", full_name="Alice", role="student")
        stu_user.set_password("StudentPass123")
        db.session.add(stu_user)
        db.session.flush()
        student = Student(
            user_id=stu_user.id,
            registration_number="REG-001",
            department_id=dept.id,
            program="B.Tech CSE",
            semester=3,
        )
        db.session.add(student)

        stu_user2 = User(username="stu_bob", email="bob@test.edu", full_name="Bob", role="student")
        stu_user2.set_password("StudentPass123")
        db.session.add(stu_user2)
        db.session.flush()
        student2 = Student(
            user_id=stu_user2.id,
            registration_number="REG-002",
            department_id=dept.id,
            program="B.Tech CSE",
            semester=3,
        )
        db.session.add(student2)
        db.session.flush()

        course = Course(
            course_code="CS101",
            title="Intro to Algorithms",
            credits=4,
            semester=3,
            department_id=dept.id,
            faculty_id=faculty.id,
        )
        db.session.add(course)
        db.session.flush()

        enrollment = Enrollment(student_id=student.id, course_id=course.id, academic_term="2026-27-S1")
        db.session.add(enrollment)
        db.session.commit()

        ids = {
            "admin_id": admin.id,
            "dept_id": dept.id,
            "faculty_id": faculty.id,
            "faculty_user_id": fac_user.id,
            "student_id": student.id,
            "student_user_id": stu_user.id,
            "student2_id": student2.id,
            "course_id": course.id,
        }

    return {
        **ids,
        "admin_headers": login_headers(client, "admin_test", "AdminPass123", "admin"),
        "faculty_headers": login_headers(client, "prof_test", "FacultyPass123", "faculty"),
        "student_headers": login_headers(client, "stu_alice", "StudentPass123", "student"),
        "student2_headers": login_headers(client, "stu_bob", "StudentPass123", "student"),
    }
