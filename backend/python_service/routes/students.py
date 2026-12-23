"""Student management, enrollment, and student portal dashboard blueprint."""

from flask import Blueprint, g, jsonify, request

from backend.python_service.extensions import db
from backend.python_service.middleware.auth import log_activity, require_role
from backend.python_service.models import Course, Department, Enrollment, Student, User
from backend.python_service.schemas.validators import (
    ValidationError,
    get_json_body,
    optional_int,
    optional_str,
    paginate_query,
    parse_pagination,
    require_int,
    require_str,
    validate_email,
    validate_password,
    validate_username,
)
from backend.python_service.services.analytics_service import get_student_dashboard

students_bp = Blueprint("students", __name__)


@students_bp.route("/api/students", methods=["GET"])
@require_role("admin", "faculty")
def list_students():
    page, per_page = parse_pagination(request.args)
    search = (request.args.get("search") or "").strip()
    dept_id = request.args.get("department_id")

    query = Student.query.join(User, Student.user_id == User.id)

    # Faculty can only see students enrolled in their assigned courses.
    if g.current_user.role == "faculty":
        faculty = g.current_user.faculty_profile
        if not faculty or not faculty.courses:
            return jsonify({
                "items": [],
                "pagination": {
                    "page": page, "per_page": per_page, "total": 0, "pages": 0,
                    "has_next": False, "has_prev": False,
                },
            }), 200
        course_ids = [c.id for c in faculty.courses]
        enrolled_student_ids = (
            db.session.query(Enrollment.student_id)
            .filter(Enrollment.course_id.in_(course_ids), Enrollment.status == "enrolled")
            .distinct()
        )
        query = query.filter(Student.id.in_(enrolled_student_ids))

    if search:
        like = f"%{search}%"
        query = query.filter(
            (Student.registration_number.ilike(like))
            | (User.username.ilike(like))
            | (User.full_name.ilike(like))
            | (User.email.ilike(like))
        )
    if dept_id and dept_id.isdigit():
        query = query.filter(Student.department_id == int(dept_id))

    query = query.order_by(Student.registration_number.asc())
    return jsonify(paginate_query(query, page, per_page)), 200


@students_bp.route("/api/students/<int:student_id>", methods=["GET"])
@require_role("admin", "faculty", "student")
def get_student(student_id: int):
    student = db.session.get(Student, student_id)
    if not student:
        return jsonify({"error": "Student not found", "code": "NOT_FOUND"}), 404

    if g.current_user.role == "student" and student.user_id != g.current_user.id:
        return jsonify({"error": "Forbidden: cannot view another student's profile", "code": "FORBIDDEN"}), 403

    if g.current_user.role == "faculty":
        faculty = g.current_user.faculty_profile
        course_ids = [c.id for c in faculty.courses] if faculty else []
        enrolled = (
            Enrollment.query.filter(
                Enrollment.student_id == student.id, Enrollment.course_id.in_(course_ids)
            ).first()
            if course_ids
            else None
        )
        if not enrolled:
            return jsonify({"error": "Forbidden: student is not enrolled in your courses", "code": "FORBIDDEN"}), 403

    data = student.to_dict()
    data["enrollments"] = [e.to_dict() for e in student.enrollments]
    return jsonify({"student": data}), 200


@students_bp.route("/api/students", methods=["POST"])
@require_role("admin")
def create_student():
    data = get_json_body()
    username = validate_username(require_str(data, "username", min_len=3, max_len=64))
    password = validate_password(require_str(data, "password", min_len=8, max_len=128))
    registration_number = require_str(data, "registration_number", min_len=2, max_len=50)
    full_name = optional_str(data, "full_name", max_len=120) or username
    email = validate_email(optional_str(data, "email", max_len=120))
    department_id = optional_int(data, "department_id", min_val=1)
    program = optional_str(data, "program", max_len=100)
    semester = optional_int(data, "semester", min_val=1, max_val=12) or 1
    admission_year = optional_int(data, "admission_year", min_val=1990, max_val=2100)
    phone = optional_str(data, "phone", max_len=30)

    if User.query.filter_by(username=username).first():
        return jsonify({"error": "Username already exists", "code": "CONFLICT"}), 409
    if email and User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already exists", "code": "CONFLICT"}), 409
    if Student.query.filter_by(registration_number=registration_number).first():
        return jsonify({"error": "Registration number already exists", "code": "CONFLICT"}), 409
    if department_id is not None and not db.session.get(Department, department_id):
        raise ValidationError("Invalid department_id.", "department_id")

    user = User(username=username, role="student", email=email, full_name=full_name)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    student = Student(
        user_id=user.id,
        registration_number=registration_number,
        department_id=department_id,
        program=program,
        semester=semester,
        admission_year=admission_year,
        phone=phone,
    )
    db.session.add(student)
    db.session.flush()
    log_activity("CREATE_STUDENT", "student", student.id, f"Created student {registration_number}")
    db.session.commit()
    return jsonify({"message": "Student created successfully", "student": student.to_dict()}), 201


@students_bp.route("/api/students/<int:student_id>", methods=["PUT", "PATCH"])
@require_role("admin")
def update_student(student_id: int):
    student = db.session.get(Student, student_id)
    if not student:
        return jsonify({"error": "Student not found", "code": "NOT_FOUND"}), 404

    data = get_json_body()
    if "registration_number" in data:
        reg = require_str(data, "registration_number", min_len=2, max_len=50)
        existing = Student.query.filter_by(registration_number=reg).first()
        if existing and existing.id != student.id:
            return jsonify({"error": "Registration number already exists", "code": "CONFLICT"}), 409
        student.registration_number = reg

    if "department_id" in data:
        dept_id = optional_int(data, "department_id", min_val=1)
        if dept_id is not None and not db.session.get(Department, dept_id):
            raise ValidationError("Invalid department_id.", "department_id")
        student.department_id = dept_id
    if "program" in data:
        student.program = optional_str(data, "program", max_len=100)
    if "semester" in data:
        student.semester = require_int(data, "semester", min_val=1, max_val=12)
    if "admission_year" in data:
        student.admission_year = optional_int(data, "admission_year", min_val=1990, max_val=2100)
    if "phone" in data:
        student.phone = optional_str(data, "phone", max_len=30)
    if "status" in data:
        status = require_str(data, "status", max_len=20)
        if status not in ("active", "graduated", "suspended", "withdrawn"):
            raise ValidationError("Invalid student status.", "status")
        student.status = status
    if student.user:
        if "full_name" in data:
            student.user.full_name = optional_str(data, "full_name", max_len=120)
        if "email" in data:
            email = validate_email(optional_str(data, "email", max_len=120))
            if email and email != student.user.email and User.query.filter_by(email=email).first():
                return jsonify({"error": "Email already exists", "code": "CONFLICT"}), 409
            student.user.email = email

    log_activity("UPDATE_STUDENT", "student", student.id, f"Updated {student.registration_number}")
    db.session.commit()
    return jsonify({"message": "Student updated successfully", "student": student.to_dict()}), 200


@students_bp.route("/api/students/<int:student_id>", methods=["DELETE"])
@require_role("admin")
def delete_student(student_id: int):
    student = db.session.get(Student, student_id)
    if not student:
        return jsonify({"error": "Student not found", "code": "NOT_FOUND"}), 404

    reg = student.registration_number
    user = student.user
    db.session.delete(student)
    if user:
        db.session.delete(user)
    log_activity("DELETE_STUDENT", "student", student_id, f"Deleted student {reg}")
    db.session.commit()
    return jsonify({"message": "Student deleted successfully"}), 200


@students_bp.route("/api/students/<int:student_id>/enrollments", methods=["POST"])
@require_role("admin")
def enroll_student(student_id: int):
    student = db.session.get(Student, student_id)
    if not student:
        return jsonify({"error": "Student not found", "code": "NOT_FOUND"}), 404

    data = get_json_body()
    course_id = require_int(data, "course_id", min_val=1)
    academic_term = optional_str(data, "academic_term", max_len=30) or "2026-27-S1"

    course = db.session.get(Course, course_id)
    if not course:
        raise ValidationError("Course not found.", "course_id")

    existing = Enrollment.query.filter_by(
        student_id=student.id, course_id=course.id, academic_term=academic_term
    ).first()
    if existing:
        return (
            jsonify(
                {
                    "error": "Student is already enrolled in this course for the selected term.",
                    "code": "CONFLICT",
                }
            ),
            409,
        )

    enrollment = Enrollment(student_id=student.id, course_id=course.id, academic_term=academic_term)
    db.session.add(enrollment)
    db.session.flush()
    log_activity(
        "ENROLL_STUDENT",
        "enrollment",
        enrollment.id,
        f"{student.registration_number} -> {course.course_code}",
    )
    db.session.commit()
    return jsonify({"message": "Student enrolled successfully", "enrollment": enrollment.to_dict()}), 201


@students_bp.route("/api/students/<int:student_id>/enrollments/<int:enrollment_id>", methods=["DELETE"])
@require_role("admin")
def unenroll_student(student_id: int, enrollment_id: int):
    enrollment = Enrollment.query.filter_by(id=enrollment_id, student_id=student_id).first()
    if not enrollment:
        return jsonify({"error": "Enrollment not found", "code": "NOT_FOUND"}), 404

    db.session.delete(enrollment)
    log_activity("UNENROLL_STUDENT", "enrollment", enrollment_id, f"Removed enrollment #{enrollment_id}")
    db.session.commit()
    return jsonify({"message": "Enrollment removed successfully"}), 200


@students_bp.route("/api/student/dashboard", methods=["GET"])
@require_role("student")
def student_dashboard():
    return jsonify(get_student_dashboard(g.current_user.student_profile)), 200
