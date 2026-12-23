"""Real database-backed analytics service for public, admin, faculty, and student dashboards."""

from datetime import timedelta

from sqlalchemy import func

from backend.python_service.extensions import db
from backend.python_service.models import (
    ActivityLog,
    Assignment,
    Attendance,
    Course,
    Department,
    Enrollment,
    Examination,
    ExaminationResult,
    Faculty,
    Notification,
    Student,
    Submission,
    Timetable,
    User,
    utcnow,
)
from backend.python_service.services.grading_service import compute_gpa


def get_public_platform_stats() -> dict:
    return {
        "students": Student.query.count(),
        "faculty": Faculty.query.count(),
        "courses": Course.query.count(),
        "departments": Department.query.count(),
    }


def get_attendance_summary(student_id: int | None = None, course_id: int | None = None) -> dict:
    query = Attendance.query
    if student_id is not None:
        query = query.filter_by(student_id=student_id)
    if course_id is not None:
        query = query.filter_by(course_id=course_id)

    rows = (
        query.with_entities(Attendance.status, func.count(Attendance.id))
        .group_by(Attendance.status)
        .all()
    )
    counts = {"present": 0, "absent": 0, "late": 0, "excused": 0}
    for status, cnt in rows:
        if status in counts:
            counts[status] = cnt

    total = sum(counts.values())
    attended = counts["present"] + counts["late"]
    effective_total = total - counts["excused"]
    percentage = round((attended / effective_total) * 100.0, 1) if effective_total > 0 else 0.0
    return {**counts, "total": total, "percentage": percentage}


def get_admin_analytics() -> dict:
    departments = Department.query.order_by(Department.name).all()
    dept_breakdown = [
        {
            "id": d.id,
            "name": d.name,
            "code": d.code,
            "courses": len(d.courses),
            "students": len(d.students),
            "faculty": len(d.faculty_members),
        }
        for d in departments
    ]

    grade_rows = (
        db.session.query(ExaminationResult.grade, func.count(ExaminationResult.id))
        .group_by(ExaminationResult.grade)
        .all()
    )
    grade_distribution = dict(grade_rows)

    recent_activities = [
        a.to_dict()
        for a in ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(15).all()
    ]

    return {
        "totals": {
            "users": User.query.count(),
            "students": Student.query.count(),
            "faculty": Faculty.query.count(),
            "departments": len(departments),
            "courses": Course.query.count(),
            "enrollments": Enrollment.query.filter_by(status="enrolled").count(),
            "assignments": Assignment.query.count(),
            "examinations": Examination.query.count(),
            "timetable_slots": Timetable.query.count(),
            "notifications": Notification.query.count(),
        },
        "attendance": get_attendance_summary(),
        "departments": dept_breakdown,
        "grade_distribution": grade_distribution,
        "recent_activities": recent_activities,
    }


def get_faculty_dashboard(faculty: Faculty | None) -> dict:
    if not faculty:
        return {
            "courses": [],
            "total_students": 0,
            "assignments_count": 0,
            "upcoming_exams": [],
            "attendance": get_attendance_summary(),
        }
    course_ids = [c.id for c in faculty.courses]
    if not course_ids:
        return {
            "faculty": faculty.to_dict(),
            "courses": [],
            "total_students": 0,
            "assignments_count": 0,
            "pending_submissions": 0,
            "upcoming_exams": [],
            "attendance": {"present": 0, "absent": 0, "late": 0, "excused": 0, "total": 0, "percentage": 0.0},
        }

    total_students = (
        db.session.query(func.count(func.distinct(Enrollment.student_id)))
        .filter(Enrollment.course_id.in_(course_ids), Enrollment.status == "enrolled")
        .scalar()
        or 0
    )
    assignments_count = Assignment.query.filter(Assignment.course_id.in_(course_ids)).count()
    pending_submissions = (
        Submission.query.join(Assignment, Submission.assignment_id == Assignment.id)
        .filter(Assignment.course_id.in_(course_ids), Submission.status != "graded")
        .count()
    )
    today = utcnow().date()
    upcoming_exams = [
        e.to_dict()
        for e in Examination.query.filter(
            Examination.course_id.in_(course_ids), Examination.exam_date >= today
        )
        .order_by(Examination.exam_date.asc())
        .limit(5)
        .all()
    ]
    rows = (
        Attendance.query.filter(Attendance.course_id.in_(course_ids))
        .with_entities(Attendance.status, func.count(Attendance.id))
        .group_by(Attendance.status)
        .all()
    )
    counts = {"present": 0, "absent": 0, "late": 0, "excused": 0}
    for status, cnt in rows:
        if status in counts:
            counts[status] = cnt
    total = sum(counts.values())
    eff = total - counts["excused"]
    pct = round(((counts["present"] + counts["late"]) / eff) * 100.0, 1) if eff > 0 else 0.0

    return {
        "faculty": faculty.to_dict(),
        "courses": [c.to_dict() for c in faculty.courses],
        "total_students": total_students,
        "assignments_count": assignments_count,
        "pending_submissions": pending_submissions,
        "upcoming_exams": upcoming_exams,
        "attendance": {**counts, "total": total, "percentage": pct},
    }


def get_student_dashboard(student: Student | None) -> dict:
    if not student:
        return {
            "student": None,
            "enrolled_courses": [],
            "attendance": {"present": 0, "absent": 0, "late": 0, "excused": 0, "total": 0, "percentage": 0.0},
            "gpa": 0.0,
            "upcoming_assignments": [],
            "upcoming_exams": [],
            "recent_results": [],
        }
    enrollments = (
        Enrollment.query.filter_by(student_id=student.id, status="enrolled").all()
    )
    course_ids = [e.course_id for e in enrollments]
    attendance = get_attendance_summary(student_id=student.id)

    published_results = (
        ExaminationResult.query.join(Examination, ExaminationResult.examination_id == Examination.id)
        .filter(
            ExaminationResult.student_id == student.id,
            Examination.results_published.is_(True),
        )
        .order_by(ExaminationResult.updated_at.desc())
        .all()
    )
    gpa = compute_gpa(published_results)

    now = utcnow()
    today = now.date()
    upcoming_assignments = []
    upcoming_exams = []
    if course_ids:
        upcoming_assignments = [
            a.to_dict()
            for a in Assignment.query.filter(
                Assignment.course_id.in_(course_ids),
                Assignment.due_date >= now - timedelta(days=1),
            )
            .order_by(Assignment.due_date.asc())
            .limit(6)
            .all()
        ]
        upcoming_exams = [
            e.to_dict()
            for e in Examination.query.filter(
                Examination.course_id.in_(course_ids),
                Examination.exam_date >= today,
            )
            .order_by(Examination.exam_date.asc())
            .limit(6)
            .all()
        ]

    return {
        "student": student.to_dict(),
        "enrolled_courses": [e.to_dict() for e in enrollments],
        "attendance": attendance,
        "gpa": gpa,
        "upcoming_assignments": upcoming_assignments,
        "upcoming_exams": upcoming_exams,
        "recent_results": [r.to_dict() for r in published_results[:6]],
    }
