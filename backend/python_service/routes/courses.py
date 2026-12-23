"""Course CRUD, prerequisites, and faculty assignment blueprint."""

from flask import Blueprint, g, jsonify, request

from backend.python_service.extensions import db
from backend.python_service.middleware.auth import log_activity, require_role
from backend.python_service.models import Course, Department, Enrollment, Faculty
from backend.python_service.schemas.validators import (
    ValidationError,
    get_json_body,
    optional_int,
    optional_str,
    paginate_query,
    parse_pagination,
    require_int,
    require_str,
)

courses_bp = Blueprint("courses", __name__)


def _resolve_prerequisites(raw_ids, self_id: int | None = None) -> list[Course]:
    if raw_ids is None:
        return []
    if not isinstance(raw_ids, list):
        raise ValidationError("'prerequisite_ids' must be a list of course IDs.", "prerequisite_ids")
    prereqs = []
    for item in raw_ids:
        try:
            pid = int(item)
        except (TypeError, ValueError):
            raise ValidationError("Each prerequisite ID must be an integer.", "prerequisite_ids") from None
        if self_id is not None and pid == self_id:
            raise ValidationError("A course cannot be a prerequisite of itself.", "prerequisite_ids")
        course = db.session.get(Course, pid)
        if not course:
            raise ValidationError(f"Prerequisite course ID {pid} does not exist.", "prerequisite_ids")
        if course not in prereqs:
            prereqs.append(course)
    return prereqs


@courses_bp.route("/api/courses", methods=["GET"])
def list_courses():
    search = (request.args.get("search") or "").strip()
    dept_id = request.args.get("department_id")
    faculty_id = request.args.get("faculty_id")

    query = Course.query
    if search:
        like = f"%{search}%"
        query = query.filter((Course.course_code.ilike(like)) | (Course.title.ilike(like)))
    if dept_id and dept_id.isdigit():
        query = query.filter_by(department_id=int(dept_id))
    if faculty_id and faculty_id.isdigit():
        query = query.filter_by(faculty_id=int(faculty_id))

    query = query.order_by(Course.course_code.asc())

    if request.args.get("paginated", "").lower() == "true" or "page" in request.args:
        page, per_page = parse_pagination(request.args)
        return jsonify(paginate_query(query, page, per_page)), 200

    # Preserve legacy array response format.
    return jsonify([c.to_dict() for c in query.all()]), 200


@courses_bp.route("/api/courses/<int:course_id>", methods=["GET"])
def get_course(course_id: int):
    course = db.session.get(Course, course_id)
    if not course:
        return jsonify({"error": "Course not found", "code": "NOT_FOUND"}), 404
    return jsonify({"course": course.to_dict()}), 200


@courses_bp.route("/api/courses", methods=["POST"])
@require_role("admin")
def create_course():
    data = get_json_body()
    course_code = require_str(data, "course_code", min_len=2, max_len=20).upper()
    title = require_str(data, "title", min_len=2, max_len=150)
    credits = require_int(data, "credits", min_val=1, max_val=12)
    department_id = require_int(data, "department_id", min_val=1)
    faculty_id = optional_int(data, "faculty_id", min_val=1)
    semester = optional_int(data, "semester", min_val=1, max_val=12)
    description = optional_str(data, "description", max_len=1000)

    if Course.query.filter_by(course_code=course_code).first():
        return jsonify({"error": "Course code already exists", "code": "CONFLICT"}), 409
    if not db.session.get(Department, department_id):
        raise ValidationError("Invalid department_id.", "department_id")
    if faculty_id is not None and not db.session.get(Faculty, faculty_id):
        raise ValidationError("Invalid faculty_id.", "faculty_id")

    prereqs = _resolve_prerequisites(data.get("prerequisite_ids"))

    course = Course(
        course_code=course_code,
        title=title,
        description=description,
        credits=credits,
        semester=semester,
        department_id=department_id,
        faculty_id=faculty_id,
    )
    course.prerequisites = prereqs
    db.session.add(course)
    db.session.flush()
    log_activity("CREATE_COURSE", "course", course.id, f"Created {course.course_code}: {course.title}")
    db.session.commit()
    return jsonify({"message": "Course added successfully", "course": course.to_dict()}), 201


@courses_bp.route("/api/courses/<int:course_id>", methods=["PUT", "PATCH"])
@require_role("admin")
def update_course(course_id: int):
    course = db.session.get(Course, course_id)
    if not course:
        return jsonify({"error": "Course not found", "code": "NOT_FOUND"}), 404

    data = get_json_body()
    if "course_code" in data:
        code = require_str(data, "course_code", min_len=2, max_len=20).upper()
        existing = Course.query.filter_by(course_code=code).first()
        if existing and existing.id != course.id:
            return jsonify({"error": "Course code already exists", "code": "CONFLICT"}), 409
        course.course_code = code

    if "title" in data:
        course.title = require_str(data, "title", min_len=2, max_len=150)
    if "description" in data:
        course.description = optional_str(data, "description", max_len=1000)
    if "credits" in data:
        course.credits = require_int(data, "credits", min_val=1, max_val=12)
    if "semester" in data:
        course.semester = optional_int(data, "semester", min_val=1, max_val=12)
    if "department_id" in data:
        dept_id = require_int(data, "department_id", min_val=1)
        if not db.session.get(Department, dept_id):
            raise ValidationError("Invalid department_id.", "department_id")
        course.department_id = dept_id
    if "faculty_id" in data:
        fid = optional_int(data, "faculty_id", min_val=1)
        if fid is not None and not db.session.get(Faculty, fid):
            raise ValidationError("Invalid faculty_id.", "faculty_id")
        course.faculty_id = fid
    if "prerequisite_ids" in data:
        course.prerequisites = _resolve_prerequisites(data.get("prerequisite_ids"), self_id=course.id)

    log_activity("UPDATE_COURSE", "course", course.id, f"Updated {course.course_code}")
    db.session.commit()
    return jsonify({"message": "Course updated successfully", "course": course.to_dict()}), 200


@courses_bp.route("/api/courses/<int:course_id>", methods=["DELETE"])
@require_role("admin")
def delete_course(course_id: int):
    course = db.session.get(Course, course_id)
    if not course:
        return jsonify({"error": "Course not found", "code": "NOT_FOUND"}), 404

    code = course.course_code
    db.session.delete(course)
    log_activity("DELETE_COURSE", "course", course_id, f"Deleted {code}")
    db.session.commit()
    return jsonify({"message": "Course deleted successfully"}), 200


@courses_bp.route("/api/courses/<int:course_id>/enrollments", methods=["GET"])
@require_role("admin", "faculty")
def list_course_enrollments(course_id: int):
    course = db.session.get(Course, course_id)
    if not course:
        return jsonify({"error": "Course not found", "code": "NOT_FOUND"}), 404

    if g.current_user.role == "faculty":
        faculty = g.current_user.faculty_profile
        if not faculty or course.faculty_id != faculty.id:
            return jsonify({"error": "Forbidden: you are not assigned to this course", "code": "FORBIDDEN"}), 403

    enrollments = Enrollment.query.filter_by(course_id=course_id).all()
    return jsonify({"course": course.to_dict(), "enrollments": [e.to_dict() for e in enrollments]}), 200
