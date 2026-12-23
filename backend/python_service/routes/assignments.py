"""Assignment creation, submission, and grading blueprint."""

from flask import Blueprint, g, jsonify, request

from backend.python_service.extensions import db
from backend.python_service.middleware.auth import log_activity, require_auth, require_role
from backend.python_service.models import Assignment, Course, Enrollment, Notification, Submission, utcnow
from backend.python_service.schemas.validators import (
    ValidationError,
    get_json_body,
    optional_float,
    optional_str,
    paginate_query,
    parse_datetime,
    parse_pagination,
    require_float,
    require_int,
    require_str,
    validate_url,
)

assignments_bp = Blueprint("assignments", __name__)


def _faculty_owns_course(course: Course) -> bool:
    if g.current_user.role != "faculty":
        return True
    faculty = g.current_user.faculty_profile
    return bool(faculty and course.faculty_id == faculty.id)


@assignments_bp.route("/api/assignments", methods=["GET"])
@require_auth
def list_assignments():
    page, per_page = parse_pagination(request.args)
    course_id = request.args.get("course_id")
    user = g.current_user

    query = Assignment.query
    student = None

    if user.role == "student":
        student = user.student_profile
        if not student:
            return jsonify({
                "items": [],
                "pagination": {
                    "page": page, "per_page": per_page, "total": 0, "pages": 0,
                    "has_next": False, "has_prev": False,
                },
            }), 200
        enrolled_ids = [
            e.course_id for e in Enrollment.query.filter_by(student_id=student.id, status="enrolled").all()
        ]
        if not enrolled_ids:
            return jsonify({
                "items": [],
                "pagination": {
                    "page": page, "per_page": per_page, "total": 0, "pages": 0,
                    "has_next": False, "has_prev": False,
                },
            }), 200
        query = query.filter(Assignment.course_id.in_(enrolled_ids))
    elif user.role == "faculty":
        faculty = user.faculty_profile
        course_ids = [c.id for c in faculty.courses] if faculty else []
        if not course_ids:
            return jsonify({
                "items": [],
                "pagination": {
                    "page": page, "per_page": per_page, "total": 0, "pages": 0,
                    "has_next": False, "has_prev": False,
                },
            }), 200
        query = query.filter(Assignment.course_id.in_(course_ids))

    if course_id and course_id.isdigit():
        query = query.filter_by(course_id=int(course_id))

    query = query.order_by(Assignment.due_date.asc())

    def serialize(assignment: Assignment) -> dict:
        data = assignment.to_dict()
        if student:
            sub = Submission.query.filter_by(assignment_id=assignment.id, student_id=student.id).first()
            data["my_submission"] = sub.to_dict() if sub else None
        return data

    return jsonify(paginate_query(query, page, per_page, serialize)), 200


@assignments_bp.route("/api/assignments", methods=["POST"])
@require_role("admin", "faculty")
def create_assignment():
    data = get_json_body()
    course_id = require_int(data, "course_id", min_val=1)
    title = require_str(data, "title", min_len=2, max_len=150)
    description = optional_str(data, "description", max_len=3000)
    due_date = parse_datetime(data.get("due_date"), "due_date")
    max_score = optional_float(data, "max_score", min_val=1, max_val=1000) or 100.0
    resource_url = validate_url(optional_str(data, "resource_url", max_len=500), "resource_url")

    course = db.session.get(Course, course_id)
    if not course:
        return jsonify({"error": "Course not found", "code": "NOT_FOUND"}), 404
    if not _faculty_owns_course(course):
        return jsonify({"error": "Forbidden: you are not assigned to this course", "code": "FORBIDDEN"}), 403

    assignment = Assignment(
        course_id=course.id,
        created_by_id=g.current_user.id,
        title=title,
        description=description,
        due_date=due_date,
        max_score=max_score,
        resource_url=resource_url,
    )
    db.session.add(assignment)
    db.session.flush()

    # Auto-notify enrolled students about new assignment deadline.
    for enrollment in Enrollment.query.filter_by(course_id=course.id, status="enrolled").all():
        if enrollment.student and enrollment.student.user_id:
            db.session.add(
                Notification(
                    user_id=enrollment.student.user_id,
                    title=f"New Assignment: {title}",
                    message=f"{course.course_code} assignment due on {due_date.strftime('%Y-%m-%d %H:%M')}.",
                    category="assignment",
                    created_by_id=g.current_user.id,
                )
            )

    log_activity("CREATE_ASSIGNMENT", "assignment", assignment.id, f"{course.course_code}: {title}")
    db.session.commit()
    return jsonify({"message": "Assignment created successfully", "assignment": assignment.to_dict()}), 201


@assignments_bp.route("/api/assignments/<int:assignment_id>", methods=["DELETE"])
@require_role("admin", "faculty")
def delete_assignment(assignment_id: int):
    assignment = db.session.get(Assignment, assignment_id)
    if not assignment:
        return jsonify({"error": "Assignment not found", "code": "NOT_FOUND"}), 404
    if assignment.course and not _faculty_owns_course(assignment.course):
        return jsonify({"error": "Forbidden: not assigned to this course", "code": "FORBIDDEN"}), 403

    title = assignment.title
    db.session.delete(assignment)
    log_activity("DELETE_ASSIGNMENT", "assignment", assignment_id, f"Deleted {title}")
    db.session.commit()
    return jsonify({"message": "Assignment deleted successfully"}), 200


@assignments_bp.route("/api/assignments/<int:assignment_id>/submit", methods=["POST"])
@require_role("student")
def submit_assignment(assignment_id: int):
    student = g.current_user.student_profile
    if not student:
        return jsonify({"error": "Student profile not linked to this account", "code": "PROFILE_MISSING"}), 400

    assignment = db.session.get(Assignment, assignment_id)
    if not assignment:
        return jsonify({"error": "Assignment not found", "code": "NOT_FOUND"}), 404

    enrolled = Enrollment.query.filter_by(
        student_id=student.id, course_id=assignment.course_id, status="enrolled"
    ).first()
    if not enrolled:
        return jsonify({"error": "Forbidden: you are not enrolled in this course", "code": "FORBIDDEN"}), 403

    data = get_json_body()
    content = optional_str(data, "content", max_len=5000)
    submission_url = validate_url(optional_str(data, "submission_url", max_len=500), "submission_url")
    if not content and not submission_url:
        raise ValidationError("Provide either submission text 'content' or a 'submission_url'.")

    now = utcnow()
    status = "late" if now > assignment.due_date else "submitted"
    sub = Submission.query.filter_by(assignment_id=assignment.id, student_id=student.id).first()
    if sub:
        sub.content = content
        sub.submission_url = submission_url
        sub.submitted_at = now
        sub.status = status
        code = 200
    else:
        sub = Submission(
            assignment_id=assignment.id,
            student_id=student.id,
            content=content,
            submission_url=submission_url,
            submitted_at=now,
            status=status,
        )
        db.session.add(sub)
        code = 201

    db.session.flush()
    log_activity("SUBMIT_ASSIGNMENT", "submission", sub.id, f"{student.registration_number} -> {assignment.title}")
    db.session.commit()
    return jsonify({"message": "Assignment submitted successfully", "submission": sub.to_dict()}), code


@assignments_bp.route("/api/assignments/<int:assignment_id>/submissions", methods=["GET"])
@require_role("admin", "faculty")
def list_submissions(assignment_id: int):
    assignment = db.session.get(Assignment, assignment_id)
    if not assignment:
        return jsonify({"error": "Assignment not found", "code": "NOT_FOUND"}), 404
    if assignment.course and not _faculty_owns_course(assignment.course):
        return jsonify({"error": "Forbidden: not assigned to this course", "code": "FORBIDDEN"}), 403

    submissions = Submission.query.filter_by(assignment_id=assignment.id).order_by(Submission.submitted_at.desc()).all()
    return jsonify({"assignment": assignment.to_dict(), "submissions": [s.to_dict() for s in submissions]}), 200


@assignments_bp.route("/api/submissions/<int:submission_id>/grade", methods=["POST", "PATCH"])
@require_role("admin", "faculty")
def grade_submission(submission_id: int):
    sub = db.session.get(Submission, submission_id)
    if not sub:
        return jsonify({"error": "Submission not found", "code": "NOT_FOUND"}), 404
    if sub.assignment and sub.assignment.course and not _faculty_owns_course(sub.assignment.course):
        return jsonify({"error": "Forbidden: not assigned to this course", "code": "FORBIDDEN"}), 403

    data = get_json_body()
    max_score = sub.assignment.max_score if sub.assignment else 100.0
    score = require_float(data, "score", min_val=0, max_val=max_score)
    feedback = optional_str(data, "feedback", max_len=2000)

    sub.score = score
    sub.feedback = feedback
    sub.status = "graded"
    log_activity("GRADE_SUBMISSION", "submission", sub.id, f"Graded submission #{sub.id}: {score}/{max_score}")
    db.session.commit()
    return jsonify({"message": "Submission graded", "submission": sub.to_dict()}), 200
