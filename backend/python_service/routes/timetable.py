"""Timetable management blueprint with scheduling conflict detection."""

from flask import Blueprint, g, jsonify, request

from backend.python_service.extensions import db
from backend.python_service.middleware.auth import log_activity, require_auth, require_role
from backend.python_service.models import Course, Enrollment, Faculty, Timetable
from backend.python_service.schemas.validators import (
    VALID_DAYS,
    ValidationError,
    get_json_body,
    optional_int,
    optional_str,
    parse_time_hhmm,
    require_choice,
    require_int,
    require_str,
)
from backend.python_service.services.timetable_service import find_timetable_conflicts

timetable_bp = Blueprint("timetable", __name__)

DAY_ORDER = {day: idx for idx, day in enumerate(VALID_DAYS)}


@timetable_bp.route("/api/timetable", methods=["GET"])
@require_auth
def list_timetable():
    user = g.current_user
    term = (request.args.get("academic_term") or "").strip()
    day = (request.args.get("day_of_week") or "").strip()
    course_id = request.args.get("course_id")

    query = Timetable.query
    if user.role == "student":
        student = user.student_profile
        enrolled_ids = (
            [e.course_id for e in Enrollment.query.filter_by(student_id=student.id, status="enrolled").all()]
            if student
            else []
        )
        if not enrolled_ids:
            return jsonify({"items": []}), 200
        query = query.filter(Timetable.course_id.in_(enrolled_ids))
    elif user.role == "faculty":
        faculty = user.faculty_profile
        if not faculty:
            return jsonify({"items": []}), 200
        course_ids = [c.id for c in faculty.courses]
        if course_ids:
            query = query.filter((Timetable.faculty_id == faculty.id) | (Timetable.course_id.in_(course_ids)))
        else:
            query = query.filter(Timetable.faculty_id == faculty.id)

    if term:
        query = query.filter_by(academic_term=term)
    if day:
        query = query.filter_by(day_of_week=day)
    if course_id and course_id.isdigit():
        query = query.filter_by(course_id=int(course_id))

    slots = sorted(
        query.all(),
        key=lambda s: (DAY_ORDER.get(s.day_of_week, 99), s.start_time),
    )
    return jsonify({"items": [s.to_dict() for s in slots]}), 200


@timetable_bp.route("/api/timetable", methods=["POST"])
@require_role("admin")
def create_timetable_slot():
    data = get_json_body()
    course_id = require_int(data, "course_id", min_val=1)
    faculty_id = optional_int(data, "faculty_id", min_val=1)
    day_of_week = require_choice(data, "day_of_week", VALID_DAYS)
    start_time = parse_time_hhmm(data.get("start_time"), "start_time")
    end_time = parse_time_hhmm(data.get("end_time"), "end_time")
    classroom = require_str(data, "classroom", min_len=1, max_len=60)
    academic_term = optional_str(data, "academic_term", max_len=30) or "2026-27-S1"

    if start_time >= end_time:
        raise ValidationError("'end_time' must be after 'start_time'.", "end_time")

    course = db.session.get(Course, course_id)
    if not course:
        return jsonify({"error": "Course not found", "code": "NOT_FOUND"}), 404
    if faculty_id is None:
        faculty_id = course.faculty_id
    elif not db.session.get(Faculty, faculty_id):
        raise ValidationError("Invalid faculty_id.", "faculty_id")

    conflicts = find_timetable_conflicts(
        day_of_week=day_of_week,
        start_time=start_time,
        end_time=end_time,
        classroom=classroom,
        academic_term=academic_term,
        course_id=course_id,
        faculty_id=faculty_id,
    )
    if conflicts:
        return (
            jsonify(
                {
                    "error": "Scheduling conflict detected.",
                    "code": "TIMETABLE_CONFLICT",
                    "conflicts": conflicts,
                }
            ),
            409,
        )

    slot = Timetable(
        course_id=course_id,
        faculty_id=faculty_id,
        day_of_week=day_of_week,
        start_time=start_time,
        end_time=end_time,
        classroom=classroom,
        academic_term=academic_term,
    )
    db.session.add(slot)
    db.session.flush()
    log_activity(
        "CREATE_TIMETABLE",
        "timetable",
        slot.id,
        f"{course.course_code} {day_of_week} {start_time}-{end_time}",
    )
    db.session.commit()
    return jsonify({"message": "Timetable slot created", "slot": slot.to_dict()}), 201


@timetable_bp.route("/api/timetable/<int:slot_id>", methods=["PUT", "PATCH"])
@require_role("admin")
def update_timetable_slot(slot_id: int):
    slot = db.session.get(Timetable, slot_id)
    if not slot:
        return jsonify({"error": "Timetable slot not found", "code": "NOT_FOUND"}), 404

    data = get_json_body()
    course_id = require_int(data, "course_id", min_val=1) if "course_id" in data else slot.course_id
    faculty_id = optional_int(data, "faculty_id", min_val=1) if "faculty_id" in data else slot.faculty_id
    day_of_week = require_choice(data, "day_of_week", VALID_DAYS) if "day_of_week" in data else slot.day_of_week
    start_time = parse_time_hhmm(data.get("start_time"), "start_time") if "start_time" in data else slot.start_time
    end_time = parse_time_hhmm(data.get("end_time"), "end_time") if "end_time" in data else slot.end_time
    classroom = require_str(data, "classroom", min_len=1, max_len=60) if "classroom" in data else slot.classroom
    academic_term = optional_str(data, "academic_term", max_len=30) or slot.academic_term

    if start_time >= end_time:
        raise ValidationError("'end_time' must be after 'start_time'.", "end_time")
    if not db.session.get(Course, course_id):
        raise ValidationError("Invalid course_id.", "course_id")
    if faculty_id is not None and not db.session.get(Faculty, faculty_id):
        raise ValidationError("Invalid faculty_id.", "faculty_id")

    conflicts = find_timetable_conflicts(
        day_of_week=day_of_week,
        start_time=start_time,
        end_time=end_time,
        classroom=classroom,
        academic_term=academic_term,
        course_id=course_id,
        faculty_id=faculty_id,
        exclude_id=slot.id,
    )
    if conflicts:
        return (
            jsonify(
                {
                    "error": "Scheduling conflict detected.",
                    "code": "TIMETABLE_CONFLICT",
                    "conflicts": conflicts,
                }
            ),
            409,
        )

    slot.course_id = course_id
    slot.faculty_id = faculty_id
    slot.day_of_week = day_of_week
    slot.start_time = start_time
    slot.end_time = end_time
    slot.classroom = classroom
    slot.academic_term = academic_term

    log_activity("UPDATE_TIMETABLE", "timetable", slot.id, f"Updated slot #{slot.id}")
    db.session.commit()
    return jsonify({"message": "Timetable slot updated", "slot": slot.to_dict()}), 200


@timetable_bp.route("/api/timetable/<int:slot_id>", methods=["DELETE"])
@require_role("admin")
def delete_timetable_slot(slot_id: int):
    slot = db.session.get(Timetable, slot_id)
    if not slot:
        return jsonify({"error": "Timetable slot not found", "code": "NOT_FOUND"}), 404

    db.session.delete(slot)
    log_activity("DELETE_TIMETABLE", "timetable", slot_id, f"Deleted slot #{slot_id}")
    db.session.commit()
    return jsonify({"message": "Timetable slot deleted"}), 200
