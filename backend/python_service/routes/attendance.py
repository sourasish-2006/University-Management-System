"""Attendance management blueprint with role-scoped access and reports."""

from flask import Blueprint, g, jsonify, request

from backend.python_service.extensions import db
from backend.python_service.middleware.auth import log_activity, require_auth, require_role
from backend.python_service.models import Attendance, Course, Enrollment, Student
from backend.python_service.schemas.validators import (
    VALID_ATTENDANCE_STATUSES,
    ValidationError,
    get_json_body,
    optional_str,
    paginate_query,
    parse_date,
    parse_pagination,
    require_choice,
    require_int,
)
from backend.python_service.services.analytics_service import get_attendance_summary

attendance_bp = Blueprint("attendance", __name__)


def _ensure_faculty_owns_course(course: Course):
    if g.current_user.role == "faculty":
        faculty = g.current_user.faculty_profile
        if not faculty or course.faculty_id != faculty.id:
            return False
    return True


@attendance_bp.route("/api/attendance", methods=["GET"])
@require_auth
def list_attendance():
    page, per_page = parse_pagination(request.args, default_per_page=30)
    course_id = request.args.get("course_id")
    student_id = request.args.get("student_id")
    date_str = request.args.get("date")

    query = Attendance.query
    user = g.current_user

    if user.role == "student":
        student = user.student_profile
        if not student:
            return jsonify({
                "items": [],
                "summary": get_attendance_summary(-1),
                "pagination": {
                    "page": page, "per_page": per_page, "total": 0, "pages": 0,
                    "has_next": False, "has_prev": False,
                },
            }), 200
        query = query.filter_by(student_id=student.id)
        if course_id and course_id.isdigit():
            query = query.filter_by(course_id=int(course_id))
        summary = get_attendance_summary(
            student_id=student.id,
            course_id=int(course_id) if course_id and course_id.isdigit() else None,
        )
    elif user.role == "faculty":
        faculty = user.faculty_profile
        course_ids = [c.id for c in faculty.courses] if faculty else []
        if not course_ids:
            return jsonify({
                "items": [],
                "summary": {
                    "present": 0, "absent": 0, "late": 0, "excused": 0,
                    "total": 0, "percentage": 0.0,
                },
                "pagination": {
                    "page": page, "per_page": per_page, "total": 0, "pages": 0,
                    "has_next": False, "has_prev": False,
                },
            }), 200
        query = query.filter(Attendance.course_id.in_(course_ids))
        if course_id and course_id.isdigit():
            cid = int(course_id)
            if cid not in course_ids:
                return jsonify({"error": "Forbidden: not assigned to this course", "code": "FORBIDDEN"}), 403
            query = query.filter_by(course_id=cid)
        if student_id and student_id.isdigit():
            query = query.filter_by(student_id=int(student_id))
        summary = get_attendance_summary(
            student_id=int(student_id) if student_id and student_id.isdigit() else None,
            course_id=int(course_id) if course_id and course_id.isdigit() else None,
        )
    else:
        if course_id and course_id.isdigit():
            query = query.filter_by(course_id=int(course_id))
        if student_id and student_id.isdigit():
            query = query.filter_by(student_id=int(student_id))
        summary = get_attendance_summary(
            student_id=int(student_id) if student_id and student_id.isdigit() else None,
            course_id=int(course_id) if course_id and course_id.isdigit() else None,
        )

    if date_str:
        query = query.filter_by(date=parse_date(date_str, "date"))

    query = query.order_by(Attendance.date.desc(), Attendance.id.desc())
    result = paginate_query(query, page, per_page)
    result["summary"] = summary
    return jsonify(result), 200


@attendance_bp.route("/api/attendance", methods=["POST"])
@require_role("admin", "faculty")
def mark_attendance():
    data = get_json_body()
    course_id = require_int(data, "course_id", min_val=1)
    student_id = require_int(data, "student_id", min_val=1)
    att_date = parse_date(data.get("date"), "date")
    status = require_choice(data, "status", VALID_ATTENDANCE_STATUSES)
    remarks = optional_str(data, "remarks", max_len=255)

    course = db.session.get(Course, course_id)
    if not course:
        return jsonify({"error": "Course not found", "code": "NOT_FOUND"}), 404
    if not _ensure_faculty_owns_course(course):
        return jsonify({"error": "Forbidden: you are not assigned to this course", "code": "FORBIDDEN"}), 403

    student = db.session.get(Student, student_id)
    if not student:
        return jsonify({"error": "Student not found", "code": "NOT_FOUND"}), 404

    record = Attendance.query.filter_by(
        course_id=course_id, student_id=student_id, date=att_date
    ).first()
    if record:
        record.status = status
        record.remarks = remarks
        record.marked_by_id = g.current_user.id
        status_code = 200
        action = "UPDATE_ATTENDANCE"
    else:
        record = Attendance(
            course_id=course_id,
            student_id=student_id,
            date=att_date,
            status=status,
            remarks=remarks,
            marked_by_id=g.current_user.id,
        )
        db.session.add(record)
        status_code = 201
        action = "MARK_ATTENDANCE"

    db.session.flush()
    log_activity(action, "attendance", record.id, f"{course.course_code} {att_date}: {status}")
    db.session.commit()
    return jsonify({"message": "Attendance saved", "attendance": record.to_dict()}), status_code


@attendance_bp.route("/api/attendance/bulk", methods=["POST"])
@require_role("admin", "faculty")
def mark_bulk_attendance():
    data = get_json_body()
    course_id = require_int(data, "course_id", min_val=1)
    att_date = parse_date(data.get("date"), "date")
    records = data.get("records")
    if not isinstance(records, list) or not records:
        raise ValidationError("'records' must be a non-empty list of attendance entries.", "records")

    course = db.session.get(Course, course_id)
    if not course:
        return jsonify({"error": "Course not found", "code": "NOT_FOUND"}), 404
    if not _ensure_faculty_owns_course(course):
        return jsonify({"error": "Forbidden: you are not assigned to this course", "code": "FORBIDDEN"}), 403

    saved = []
    for entry in records:
        if not isinstance(entry, dict):
            raise ValidationError("Each attendance record must be an object.", "records")
        student_id = require_int(entry, "student_id", min_val=1)
        status = require_choice(entry, "status", VALID_ATTENDANCE_STATUSES)
        remarks = optional_str(entry, "remarks", max_len=255)

        if not db.session.get(Student, student_id):
            raise ValidationError(f"Student ID {student_id} not found.", "student_id")

        rec = Attendance.query.filter_by(
            course_id=course_id, student_id=student_id, date=att_date
        ).first()
        if rec:
            rec.status = status
            rec.remarks = remarks
            rec.marked_by_id = g.current_user.id
        else:
            rec = Attendance(
                course_id=course_id,
                student_id=student_id,
                date=att_date,
                status=status,
                remarks=remarks,
                marked_by_id=g.current_user.id,
            )
            db.session.add(rec)
        saved.append(rec)

    log_activity("BULK_ATTENDANCE", "attendance", course.id, f"{course.course_code} {att_date} ({len(saved)} rows)")
    db.session.commit()
    return jsonify({"message": f"Saved {len(saved)} attendance records.", "records": [r.to_dict() for r in saved]}), 200


@attendance_bp.route("/api/attendance/report", methods=["GET"])
@require_role("admin", "faculty")
def attendance_report():
    course_id = request.args.get("course_id")
    if not course_id or not course_id.isdigit():
        raise ValidationError("Query parameter 'course_id' is required.", "course_id")
    course = db.session.get(Course, int(course_id))
    if not course:
        return jsonify({"error": "Course not found", "code": "NOT_FOUND"}), 404
    if not _ensure_faculty_owns_course(course):
        return jsonify({"error": "Forbidden: you are not assigned to this course", "code": "FORBIDDEN"}), 403

    enrollments = Enrollment.query.filter_by(course_id=course.id, status="enrolled").all()
    report_rows = []
    for enr in enrollments:
        student = enr.student
        if not student:
            continue
        summary = get_attendance_summary(student_id=student.id, course_id=course.id)
        report_rows.append(
            {
                "student_id": student.id,
                "registration_number": student.registration_number,
                "student_name": (student.user.full_name or student.user.username) if student.user else None,
                **summary,
            }
        )

    return (
        jsonify(
            {
                "course": course.to_dict(include_prereqs=False),
                "overall": get_attendance_summary(course_id=course.id),
                "students": report_rows,
            }
        ),
        200,
    )
