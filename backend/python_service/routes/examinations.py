"""Examinations, graded results, GPA reports, and secured legacy result endpoints."""

from flask import Blueprint, g, jsonify, request

from backend.python_service.extensions import db
from backend.python_service.middleware.auth import log_activity, require_auth, require_role
from backend.python_service.models import (
    Course,
    Enrollment,
    Examination,
    ExaminationResult,
    Notification,
    ResultCircular,
    Student,
    StudentResult,
    utcnow,
)
from backend.python_service.schemas.validators import (
    VALID_EXAM_TYPES,
    ValidationError,
    get_json_body,
    optional_float,
    optional_str,
    paginate_query,
    parse_date,
    parse_pagination,
    parse_time_hhmm,
    require_choice,
    require_float,
    require_int,
    require_str,
    validate_url,
)
from backend.python_service.services.grading_service import compute_gpa, compute_grade

examinations_bp = Blueprint("examinations", __name__)


def _faculty_owns_course(course: Course) -> bool:
    if g.current_user.role != "faculty":
        return True
    faculty = g.current_user.faculty_profile
    return bool(faculty and course.faculty_id == faculty.id)


@examinations_bp.route("/api/examinations", methods=["GET"])
@require_auth
def list_examinations():
    page, per_page = parse_pagination(request.args)
    course_id = request.args.get("course_id")
    user = g.current_user

    query = Examination.query
    if user.role == "student":
        student = user.student_profile
        enrolled_ids = (
            [e.course_id for e in Enrollment.query.filter_by(student_id=student.id, status="enrolled").all()]
            if student
            else []
        )
        if not enrolled_ids:
            return jsonify({
                "items": [],
                "pagination": {
                    "page": page, "per_page": per_page, "total": 0, "pages": 0,
                    "has_next": False, "has_prev": False,
                },
            }), 200
        query = query.filter(Examination.course_id.in_(enrolled_ids))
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
        query = query.filter(Examination.course_id.in_(course_ids))

    if course_id and course_id.isdigit():
        query = query.filter_by(course_id=int(course_id))

    query = query.order_by(Examination.exam_date.asc(), Examination.start_time.asc())
    return jsonify(paginate_query(query, page, per_page)), 200


@examinations_bp.route("/api/examinations", methods=["POST"])
@require_role("admin", "faculty")
def create_examination():
    data = get_json_body()
    course_id = require_int(data, "course_id", min_val=1)
    title = require_str(data, "title", min_len=2, max_len=150)
    exam_type = require_choice(data, "exam_type", VALID_EXAM_TYPES) if data.get("exam_type") else "final"
    exam_date = parse_date(data.get("exam_date"), "exam_date")
    start_time = parse_time_hhmm(data.get("start_time"), "start_time")
    end_time = parse_time_hhmm(data.get("end_time"), "end_time")
    if start_time >= end_time:
        raise ValidationError("'end_time' must be after 'start_time'.", "end_time")
    room = optional_str(data, "room", max_len=60)
    max_marks = optional_float(data, "max_marks", min_val=1, max_val=1000) or 100.0
    semester = optional_str(data, "semester", max_len=30)

    course = db.session.get(Course, course_id)
    if not course:
        return jsonify({"error": "Course not found", "code": "NOT_FOUND"}), 404
    if not _faculty_owns_course(course):
        return jsonify({"error": "Forbidden: not assigned to this course", "code": "FORBIDDEN"}), 403

    exam = Examination(
        course_id=course.id,
        title=title,
        exam_type=exam_type,
        exam_date=exam_date,
        start_time=start_time,
        end_time=end_time,
        room=room,
        max_marks=max_marks,
        semester=semester,
    )
    db.session.add(exam)
    db.session.flush()

    for enrollment in Enrollment.query.filter_by(course_id=course.id, status="enrolled").all():
        if enrollment.student and enrollment.student.user_id:
            db.session.add(
                Notification(
                    user_id=enrollment.student.user_id,
                    title=f"Exam Scheduled: {title}",
                    message=f"{course.course_code} ({exam_type}) on {exam_date.isoformat()} {start_time}-{end_time}"
                    + (f" in {room}." if room else "."),
                    category="exam",
                    created_by_id=g.current_user.id,
                )
            )

    log_activity("CREATE_EXAM", "examination", exam.id, f"{course.course_code}: {title}")
    db.session.commit()
    return jsonify({"message": "Examination scheduled successfully", "examination": exam.to_dict()}), 201


@examinations_bp.route("/api/examinations/<int:exam_id>/publish", methods=["POST"])
@require_role("admin", "faculty")
def publish_exam_results(exam_id: int):
    exam = db.session.get(Examination, exam_id)
    if not exam:
        return jsonify({"error": "Examination not found", "code": "NOT_FOUND"}), 404
    if exam.course and not _faculty_owns_course(exam.course):
        return jsonify({"error": "Forbidden: not assigned to this course", "code": "FORBIDDEN"}), 403

    exam.results_published = True
    now = utcnow()
    for r in exam.results:
        r.published_at = r.published_at or now
        if r.student and r.student.user_id:
            db.session.add(
                Notification(
                    user_id=r.student.user_id,
                    title=f"Results Published: {exam.title}",
                    message=f"Grade published for {exam.course.course_code if exam.course else 'course'}: {r.grade}.",
                    category="exam",
                    created_by_id=g.current_user.id,
                )
            )
    log_activity("PUBLISH_RESULTS", "examination", exam.id, f"Published results for {exam.title}")
    db.session.commit()
    return jsonify({"message": "Examination results published", "examination": exam.to_dict()}), 200


@examinations_bp.route("/api/examinations/<int:exam_id>/results", methods=["GET"])
@require_auth
def get_exam_results_list(exam_id: int):
    exam = db.session.get(Examination, exam_id)
    if not exam:
        return jsonify({"error": "Examination not found", "code": "NOT_FOUND"}), 404

    user = g.current_user
    if user.role == "student":
        student = user.student_profile
        if not student or not exam.results_published:
            return jsonify({"examination": exam.to_dict(), "results": []}), 200
        results = ExaminationResult.query.filter_by(examination_id=exam.id, student_id=student.id).all()
    elif user.role == "faculty":
        if exam.course and not _faculty_owns_course(exam.course):
            return jsonify({"error": "Forbidden: not assigned to this course", "code": "FORBIDDEN"}), 403
        results = ExaminationResult.query.filter_by(examination_id=exam.id).all()
    else:
        results = ExaminationResult.query.filter_by(examination_id=exam.id).all()

    return jsonify({"examination": exam.to_dict(), "results": [r.to_dict() for r in results]}), 200


@examinations_bp.route("/api/examinations/<int:exam_id>/results", methods=["POST"])
@require_role("admin", "faculty")
def record_exam_result(exam_id: int):
    exam = db.session.get(Examination, exam_id)
    if not exam:
        return jsonify({"error": "Examination not found", "code": "NOT_FOUND"}), 404
    if exam.course and not _faculty_owns_course(exam.course):
        return jsonify({"error": "Forbidden: not assigned to this course", "code": "FORBIDDEN"}), 403

    data = get_json_body()
    student_id = require_int(data, "student_id", min_val=1)
    marks = require_float(data, "marks_obtained", min_val=0, max_val=exam.max_marks)
    remarks = optional_str(data, "remarks", max_len=255)

    student = db.session.get(Student, student_id)
    if not student:
        return jsonify({"error": "Student not found", "code": "NOT_FOUND"}), 404

    grade, grade_points = compute_grade(marks, exam.max_marks)
    result = ExaminationResult.query.filter_by(examination_id=exam.id, student_id=student.id).first()
    if result:
        result.marks_obtained = marks
        result.grade = grade
        result.grade_points = grade_points
        result.remarks = remarks
        result.published_by_id = g.current_user.id
        status_code = 200
    else:
        result = ExaminationResult(
            examination_id=exam.id,
            student_id=student.id,
            marks_obtained=marks,
            grade=grade,
            grade_points=grade_points,
            remarks=remarks,
            published_by_id=g.current_user.id,
            published_at=utcnow() if exam.results_published else None,
        )
        db.session.add(result)
        status_code = 201

    db.session.flush()
    log_activity("RECORD_RESULT", "exam_result", result.id, f"{student.registration_number} -> {exam.title}: {grade}")
    db.session.commit()
    return jsonify({"message": "Result saved successfully", "result": result.to_dict()}), status_code


@examinations_bp.route("/api/student/me/results", methods=["GET"])
@require_role("student")
def get_my_results():
    student = g.current_user.student_profile
    published = []
    if student:
        published = (
            ExaminationResult.query.join(Examination, ExaminationResult.examination_id == Examination.id)
            .filter(
                ExaminationResult.student_id == student.id,
                Examination.results_published.is_(True),
            )
            .order_by(Examination.exam_date.desc())
            .all()
        )
    legacy = StudentResult.query.filter_by(
        registration_number=(student.registration_number if student else g.current_user.username)
    ).all()
    return (
        jsonify(
            {
                "gpa": compute_gpa(published),
                "results": [r.to_dict() for r in published],
                "legacy_results": [r.to_dict() for r in legacy],
            }
        ),
        200,
    )


# --- Public & Legacy Result Circular APIs (Hardened) ---


@examinations_bp.route("/api/public/results", methods=["GET"])
def get_public_result_circulars():
    results = ResultCircular.query.order_by(ResultCircular.created_at.desc()).all()
    hierarchy: dict[str, dict[str, list[dict]]] = {}
    for r in results:
        hierarchy.setdefault(r.parent_level, {}).setdefault(r.program, []).append(r.to_dict())
    return jsonify(hierarchy), 200


@examinations_bp.route("/api/faculty/results", methods=["POST"])
@require_role("admin", "faculty")
def add_result_circular():
    data = get_json_body()
    parent_level = require_str(data, "parent_level", min_len=2, max_len=20)
    program = require_str(data, "program", min_len=2, max_len=50)
    title = require_str(data, "title", min_len=2, max_len=150)
    result_link = validate_url(
        require_str(data, "result_link", min_len=1, max_len=500),
        "result_link",
        allow_relative=False,
    )

    circular = ResultCircular(
        parent_level=parent_level,
        program=program,
        title=title,
        result_link=result_link,
    )
    db.session.add(circular)
    db.session.flush()
    log_activity("UPLOAD_RESULT_CIRCULAR", "result_circular", circular.id, title)
    db.session.commit()
    return jsonify({"message": "Result uploaded successfully", "result": circular.to_dict()}), 201


@examinations_bp.route("/api/faculty/student-result", methods=["POST"])
@require_role("admin", "faculty")
def add_legacy_student_result():
    """Secured legacy endpoint: no longer auto-creates insecure student accounts."""
    data = get_json_body()
    registration_number = require_str(data, "registration_number", min_len=2, max_len=50)
    subject = require_str(data, "subject", min_len=2, max_len=150)
    grade = require_str(data, "grade", min_len=1, max_len=5).upper()
    credits = require_int(data, "credits", min_val=1, max_val=12)
    semester = optional_str(data, "semester", max_len=20)

    result = StudentResult(
        registration_number=registration_number,
        subject=subject,
        grade=grade,
        credits=credits,
        semester=semester,
    )
    db.session.add(result)
    db.session.flush()
    log_activity("ADD_LEGACY_RESULT", "student_result", result.id, f"{registration_number}: {subject}")
    db.session.commit()
    return jsonify({"message": "Student result added successfully", "result": result.to_dict()}), 201


@examinations_bp.route("/api/student/results/<registration_number>", methods=["GET"])
@require_auth
def get_legacy_student_results(registration_number: str):
    """Secured legacy endpoint: students may ONLY access their own results."""
    user = g.current_user
    if user.role == "student":
        allowed = {user.username}
        if user.student_profile:
            allowed.add(user.student_profile.registration_number)
        if registration_number not in allowed:
            return (
                jsonify(
                    {
                        "error": "Forbidden: you may only view your own examination results.",
                        "code": "FORBIDDEN",
                    }
                ),
                403,
            )

    results = StudentResult.query.filter_by(registration_number=registration_number).all()
    return jsonify([r.to_dict() for r in results]), 200
