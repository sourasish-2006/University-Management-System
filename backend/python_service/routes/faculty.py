"""Faculty management and faculty portal dashboard blueprint."""

from flask import Blueprint, g, jsonify, request

from backend.python_service.extensions import db
from backend.python_service.middleware.auth import log_activity, require_role
from backend.python_service.models import Course, Department, Faculty, User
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
from backend.python_service.services.analytics_service import get_faculty_dashboard

faculty_bp = Blueprint("faculty", __name__)


@faculty_bp.route("/api/faculty", methods=["GET"])
@require_role("admin", "faculty")
def list_faculty():
    page, per_page = parse_pagination(request.args)
    search = (request.args.get("search") or "").strip()
    dept_id = request.args.get("department_id")

    query = Faculty.query.join(User, Faculty.user_id == User.id)
    if search:
        like = f"%{search}%"
        query = query.filter(
            (Faculty.employee_id.ilike(like))
            | (User.username.ilike(like))
            | (User.full_name.ilike(like))
            | (Faculty.designation.ilike(like))
        )
    if dept_id and dept_id.isdigit():
        query = query.filter(Faculty.department_id == int(dept_id))

    query = query.order_by(Faculty.employee_id.asc())
    return jsonify(paginate_query(query, page, per_page)), 200


@faculty_bp.route("/api/faculty/<int:faculty_id>", methods=["GET"])
@require_role("admin", "faculty")
def get_faculty(faculty_id: int):
    faculty = db.session.get(Faculty, faculty_id)
    if not faculty:
        return jsonify({"error": "Faculty member not found", "code": "NOT_FOUND"}), 404

    data = faculty.to_dict()
    data["courses"] = [c.to_dict(include_prereqs=False) for c in faculty.courses]
    return jsonify({"faculty": data}), 200


@faculty_bp.route("/api/faculty", methods=["POST"])
@require_role("admin")
def create_faculty():
    data = get_json_body()
    username = validate_username(require_str(data, "username", min_len=3, max_len=64))
    password = validate_password(require_str(data, "password", min_len=8, max_len=128))
    employee_id = require_str(data, "employee_id", min_len=2, max_len=50)
    full_name = optional_str(data, "full_name", max_len=120) or username
    email = validate_email(optional_str(data, "email", max_len=120))
    department_id = optional_int(data, "department_id", min_val=1)
    designation = optional_str(data, "designation", max_len=100)
    specialization = optional_str(data, "specialization", max_len=150)
    office_location = optional_str(data, "office_location", max_len=100)
    phone = optional_str(data, "phone", max_len=30)

    if User.query.filter_by(username=username).first():
        return jsonify({"error": "Username already exists", "code": "CONFLICT"}), 409
    if email and User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already exists", "code": "CONFLICT"}), 409
    if Faculty.query.filter_by(employee_id=employee_id).first():
        return jsonify({"error": "Employee ID already exists", "code": "CONFLICT"}), 409
    if department_id is not None and not db.session.get(Department, department_id):
        raise ValidationError("Invalid department_id.", "department_id")

    user = User(username=username, role="faculty", email=email, full_name=full_name)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    faculty = Faculty(
        user_id=user.id,
        employee_id=employee_id,
        department_id=department_id,
        designation=designation,
        specialization=specialization,
        office_location=office_location,
        phone=phone,
    )
    db.session.add(faculty)
    db.session.flush()
    log_activity("CREATE_FACULTY", "faculty", faculty.id, f"Created faculty {employee_id}")
    db.session.commit()
    return jsonify({"message": "Faculty member created successfully", "faculty": faculty.to_dict()}), 201


@faculty_bp.route("/api/faculty/<int:faculty_id>", methods=["PUT", "PATCH"])
@require_role("admin")
def update_faculty(faculty_id: int):
    faculty = db.session.get(Faculty, faculty_id)
    if not faculty:
        return jsonify({"error": "Faculty member not found", "code": "NOT_FOUND"}), 404

    data = get_json_body()
    if "employee_id" in data:
        emp_id = require_str(data, "employee_id", min_len=2, max_len=50)
        existing = Faculty.query.filter_by(employee_id=emp_id).first()
        if existing and existing.id != faculty.id:
            return jsonify({"error": "Employee ID already exists", "code": "CONFLICT"}), 409
        faculty.employee_id = emp_id
    if "department_id" in data:
        dept_id = optional_int(data, "department_id", min_val=1)
        if dept_id is not None and not db.session.get(Department, dept_id):
            raise ValidationError("Invalid department_id.", "department_id")
        faculty.department_id = dept_id
    if "designation" in data:
        faculty.designation = optional_str(data, "designation", max_len=100)
    if "specialization" in data:
        faculty.specialization = optional_str(data, "specialization", max_len=150)
    if "office_location" in data:
        faculty.office_location = optional_str(data, "office_location", max_len=100)
    if "phone" in data:
        faculty.phone = optional_str(data, "phone", max_len=30)
    if faculty.user:
        if "full_name" in data:
            faculty.user.full_name = optional_str(data, "full_name", max_len=120)
        if "email" in data:
            email = validate_email(optional_str(data, "email", max_len=120))
            if email and email != faculty.user.email and User.query.filter_by(email=email).first():
                return jsonify({"error": "Email already exists", "code": "CONFLICT"}), 409
            faculty.user.email = email

    log_activity("UPDATE_FACULTY", "faculty", faculty.id, f"Updated {faculty.employee_id}")
    db.session.commit()
    return jsonify({"message": "Faculty member updated successfully", "faculty": faculty.to_dict()}), 200


@faculty_bp.route("/api/faculty/<int:faculty_id>/courses", methods=["POST"])
@require_role("admin")
def assign_course(faculty_id: int):
    faculty = db.session.get(Faculty, faculty_id)
    if not faculty:
        return jsonify({"error": "Faculty member not found", "code": "NOT_FOUND"}), 404

    data = get_json_body()
    course_id = require_int(data, "course_id", min_val=1)
    course = db.session.get(Course, course_id)
    if not course:
        return jsonify({"error": "Course not found", "code": "NOT_FOUND"}), 404

    course.faculty_id = faculty.id
    log_activity("ASSIGN_COURSE", "course", course.id, f"Assigned {course.course_code} to {faculty.employee_id}")
    db.session.commit()
    return jsonify({"message": "Course assigned successfully", "course": course.to_dict()}), 200


@faculty_bp.route("/api/faculty/<int:faculty_id>", methods=["DELETE"])
@require_role("admin")
def delete_faculty(faculty_id: int):
    faculty = db.session.get(Faculty, faculty_id)
    if not faculty:
        return jsonify({"error": "Faculty member not found", "code": "NOT_FOUND"}), 404

    emp_id = faculty.employee_id
    user = faculty.user
    for c in faculty.courses:
        c.faculty_id = None
    db.session.delete(faculty)
    if user:
        db.session.delete(user)
    log_activity("DELETE_FACULTY", "faculty", faculty_id, f"Deleted faculty {emp_id}")
    db.session.commit()
    return jsonify({"message": "Faculty member deleted successfully"}), 200


@faculty_bp.route("/api/faculty/dashboard", methods=["GET"])
@require_role("faculty")
def faculty_dashboard():
    return jsonify(get_faculty_dashboard(g.current_user.faculty_profile)), 200
