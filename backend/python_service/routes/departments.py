"""Department CRUD blueprint."""

from flask import Blueprint, jsonify, request

from backend.python_service.extensions import db
from backend.python_service.middleware.auth import log_activity, require_role
from backend.python_service.models import Department
from backend.python_service.schemas.validators import (
    get_json_body,
    optional_str,
    paginate_query,
    parse_pagination,
    require_str,
)

departments_bp = Blueprint("departments", __name__)


@departments_bp.route("/api/departments", methods=["GET"])
def list_departments():
    """Return departments. Supports optional ?paginated=true&search=...&page=1&per_page=20."""
    search = (request.args.get("search") or "").strip()
    query = Department.query
    if search:
        like = f"%{search}%"
        query = query.filter(
            (Department.name.ilike(like))
            | (Department.code.ilike(like))
            | (Department.head_of_department.ilike(like))
        )
    query = query.order_by(Department.name.asc())

    if request.args.get("paginated", "").lower() == "true" or "page" in request.args:
        page, per_page = parse_pagination(request.args)
        return (
            jsonify(
                paginate_query(query, page, per_page, lambda d: d.to_dict(include_counts=True))
            ),
            200,
        )

    # Preserve legacy array response format for backward compatibility.
    return jsonify([d.to_dict(include_counts=True) for d in query.all()]), 200


@departments_bp.route("/api/departments/<int:dept_id>", methods=["GET"])
def get_department(dept_id: int):
    dept = db.session.get(Department, dept_id)
    if not dept:
        return jsonify({"error": "Department not found", "code": "NOT_FOUND"}), 404
    return jsonify({"department": dept.to_dict(include_counts=True)}), 200


@departments_bp.route("/api/departments", methods=["POST"])
@require_role("admin")
def create_department():
    data = get_json_body()
    name = require_str(data, "name", min_len=2, max_len=100)
    code = optional_str(data, "code", max_len=20)
    if code:
        code = code.upper()
    hod = optional_str(data, "head_of_department", max_len=120)
    description = optional_str(data, "description", max_len=1000)

    if Department.query.filter(db.func.lower(Department.name) == name.lower()).first():
        return jsonify({"error": "Department already exists", "code": "CONFLICT"}), 409
    if code and Department.query.filter_by(code=code).first():
        return jsonify({"error": "Department code already exists", "code": "CONFLICT"}), 409

    dept = Department(name=name, code=code, head_of_department=hod, description=description)
    db.session.add(dept)
    db.session.flush()
    log_activity("CREATE_DEPARTMENT", "department", dept.id, f"Created {dept.name}")
    db.session.commit()
    return jsonify({"message": "Department added successfully", "department": dept.to_dict(include_counts=True)}), 201


@departments_bp.route("/api/departments/<int:dept_id>", methods=["PUT", "PATCH"])
@require_role("admin")
def update_department(dept_id: int):
    dept = db.session.get(Department, dept_id)
    if not dept:
        return jsonify({"error": "Department not found", "code": "NOT_FOUND"}), 404

    data = get_json_body()
    if "name" in data:
        name = require_str(data, "name", min_len=2, max_len=100)
        existing = Department.query.filter(db.func.lower(Department.name) == name.lower()).first()
        if existing and existing.id != dept.id:
            return jsonify({"error": "Department name already in use", "code": "CONFLICT"}), 409
        dept.name = name

    if "code" in data:
        code = optional_str(data, "code", max_len=20)
        if code:
            code = code.upper()
            existing = Department.query.filter_by(code=code).first()
            if existing and existing.id != dept.id:
                return jsonify({"error": "Department code already in use", "code": "CONFLICT"}), 409
        dept.code = code

    if "head_of_department" in data:
        dept.head_of_department = optional_str(data, "head_of_department", max_len=120)
    if "description" in data:
        dept.description = optional_str(data, "description", max_len=1000)

    log_activity("UPDATE_DEPARTMENT", "department", dept.id, f"Updated {dept.name}")
    db.session.commit()
    return jsonify({"message": "Department updated successfully", "department": dept.to_dict(include_counts=True)}), 200


@departments_bp.route("/api/departments/<int:dept_id>", methods=["DELETE"])
@require_role("admin")
def delete_department(dept_id: int):
    dept = db.session.get(Department, dept_id)
    if not dept:
        return jsonify({"error": "Department not found", "code": "NOT_FOUND"}), 404

    if dept.courses:
        return (
            jsonify(
                {
                    "error": "Cannot delete department while courses are assigned to it.",
                    "code": "DEPARTMENT_IN_USE",
                }
            ),
            409,
        )

    name = dept.name
    db.session.delete(dept)
    log_activity("DELETE_DEPARTMENT", "department", dept_id, f"Deleted {name}")
    db.session.commit()
    return jsonify({"message": "Department deleted successfully"}), 200
