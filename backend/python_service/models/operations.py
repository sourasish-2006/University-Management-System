"""Academic operations models: Attendance, Assignment, Submission, Examination, Result, Timetable."""

from __future__ import annotations

from sqlalchemy.orm import Mapped, relationship

from backend.python_service.extensions import BaseModel, db
from backend.python_service.models.academic import Course, Faculty, Student
from backend.python_service.models.user import TimestampMixin, User, utcnow


class Attendance(TimestampMixin, BaseModel):
    __tablename__ = "attendance"
    __table_args__ = (
        db.UniqueConstraint("course_id", "student_id", "date", name="uq_attendance_course_student_date"),
    )

    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(
        db.Integer, db.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id = db.Column(
        db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    marked_by_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    date = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False)  # present, absent, late, excused
    remarks = db.Column(db.String(255), nullable=True)

    course: Mapped[Course | None] = relationship("Course", back_populates="attendance_records")
    student: Mapped[Student | None] = relationship("Student", back_populates="attendance_records")
    marked_by: Mapped[User | None] = relationship("User", foreign_keys=[marked_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "course_id": self.course_id,
            "course_code": self.course.course_code if self.course else None,
            "course_title": self.course.title if self.course else None,
            "student_id": self.student_id,
            "student_name": (
                (self.student.user.full_name or self.student.user.username)
                if self.student and self.student.user
                else None
            ),
            "registration_number": self.student.registration_number if self.student else None,
            "date": self.date.isoformat() if self.date else None,
            "status": self.status,
            "remarks": self.remarks,
            "marked_by_id": self.marked_by_id,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Assignment(TimestampMixin, BaseModel):
    __tablename__ = "assignments"

    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(
        db.Integer, db.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    due_date = db.Column(db.DateTime, nullable=False, index=True)
    max_score = db.Column(db.Float, nullable=False, default=100.0)
    resource_url = db.Column(db.String(500), nullable=True)

    course: Mapped[Course | None] = relationship("Course", back_populates="assignments")
    created_by: Mapped[User | None] = relationship("User", foreign_keys=[created_by_id])
    submissions: Mapped[list[Submission]] = relationship(
        "Submission", back_populates="assignment", cascade="all, delete-orphan", lazy=True
    )

    def to_dict(self, include_submission_count: bool = True) -> dict:
        data = {
            "id": self.id,
            "course_id": self.course_id,
            "course_code": self.course.course_code if self.course else None,
            "course_title": self.course.title if self.course else None,
            "title": self.title,
            "description": self.description,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "max_score": self.max_score,
            "resource_url": self.resource_url,
            "created_by_id": self.created_by_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_submission_count:
            data["submission_count"] = len(self.submissions)
        return data


class Submission(TimestampMixin, BaseModel):
    __tablename__ = "submissions"
    __table_args__ = (
        db.UniqueConstraint("assignment_id", "student_id", name="uq_submission_assignment_student"),
    )

    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(
        db.Integer, db.ForeignKey("assignments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id = db.Column(
        db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    content = db.Column(db.Text, nullable=True)
    submission_url = db.Column(db.String(500), nullable=True)
    submitted_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    score = db.Column(db.Float, nullable=True)
    feedback = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="submitted")  # submitted, late, graded

    assignment: Mapped[Assignment | None] = relationship("Assignment", back_populates="submissions")
    student: Mapped[Student | None] = relationship("Student", back_populates="submissions")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "assignment_id": self.assignment_id,
            "assignment_title": self.assignment.title if self.assignment else None,
            "student_id": self.student_id,
            "student_name": (
                (self.student.user.full_name or self.student.user.username)
                if self.student and self.student.user
                else None
            ),
            "registration_number": self.student.registration_number if self.student else None,
            "content": self.content,
            "submission_url": self.submission_url,
            "submitted_at": self.submitted_at.isoformat() if self.submitted_at else None,
            "score": self.score,
            "feedback": self.feedback,
            "status": self.status,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Examination(TimestampMixin, BaseModel):
    __tablename__ = "examinations"

    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(
        db.Integer, db.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = db.Column(db.String(150), nullable=False)
    exam_type = db.Column(db.String(30), nullable=False, default="final")  # midterm, final, quiz, practical
    exam_date = db.Column(db.Date, nullable=False, index=True)
    start_time = db.Column(db.String(5), nullable=False)  # HH:MM
    end_time = db.Column(db.String(5), nullable=False)  # HH:MM
    room = db.Column(db.String(60), nullable=True)
    max_marks = db.Column(db.Float, nullable=False, default=100.0)
    semester = db.Column(db.String(30), nullable=True)
    results_published = db.Column(db.Boolean, nullable=False, default=False)

    course: Mapped[Course | None] = relationship("Course", back_populates="examinations")
    results: Mapped[list[ExaminationResult]] = relationship(
        "ExaminationResult", back_populates="examination", cascade="all, delete-orphan", lazy=True
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "course_id": self.course_id,
            "course_code": self.course.course_code if self.course else None,
            "course_title": self.course.title if self.course else None,
            "title": self.title,
            "exam_type": self.exam_type,
            "exam_date": self.exam_date.isoformat() if self.exam_date else None,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "room": self.room,
            "max_marks": self.max_marks,
            "semester": self.semester,
            "results_published": self.results_published,
            "result_count": len(self.results),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class ExaminationResult(TimestampMixin, BaseModel):
    __tablename__ = "exam_results"
    __table_args__ = (
        db.UniqueConstraint("examination_id", "student_id", name="uq_exam_result_exam_student"),
    )

    id = db.Column(db.Integer, primary_key=True)
    examination_id = db.Column(
        db.Integer, db.ForeignKey("examinations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id = db.Column(
        db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    marks_obtained = db.Column(db.Float, nullable=False)
    grade = db.Column(db.String(5), nullable=False)
    grade_points = db.Column(db.Float, nullable=False)
    remarks = db.Column(db.String(255), nullable=True)
    published_by_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    published_at = db.Column(db.DateTime, nullable=True)

    examination: Mapped[Examination | None] = relationship("Examination", back_populates="results")
    student: Mapped[Student | None] = relationship("Student", back_populates="exam_results")
    published_by: Mapped[User | None] = relationship("User", foreign_keys=[published_by_id])

    def to_dict(self) -> dict:
        exam = self.examination
        course = exam.course if exam else None
        return {
            "id": self.id,
            "examination_id": self.examination_id,
            "examination_title": exam.title if exam else None,
            "exam_type": exam.exam_type if exam else None,
            "semester": exam.semester if exam else None,
            "results_published": exam.results_published if exam else False,
            "max_marks": exam.max_marks if exam else None,
            "course_id": course.id if course else None,
            "course_code": course.course_code if course else None,
            "course_title": course.title if course else None,
            "credits": course.credits if course else None,
            "student_id": self.student_id,
            "student_name": (
                (self.student.user.full_name or self.student.user.username)
                if self.student and self.student.user
                else None
            ),
            "registration_number": self.student.registration_number if self.student else None,
            "marks_obtained": self.marks_obtained,
            "grade": self.grade,
            "grade_points": self.grade_points,
            "remarks": self.remarks,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Timetable(TimestampMixin, BaseModel):
    __tablename__ = "timetables"

    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(
        db.Integer, db.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    faculty_id = db.Column(
        db.Integer, db.ForeignKey("faculty.id", ondelete="SET NULL"), nullable=True, index=True
    )
    day_of_week = db.Column(db.String(12), nullable=False, index=True)  # Monday..Saturday
    start_time = db.Column(db.String(5), nullable=False)  # HH:MM
    end_time = db.Column(db.String(5), nullable=False)  # HH:MM
    classroom = db.Column(db.String(60), nullable=False, index=True)
    academic_term = db.Column(db.String(30), nullable=False, default="2026-27-S1", index=True)

    course: Mapped[Course | None] = relationship("Course", back_populates="timetable_entries")
    faculty: Mapped[Faculty | None] = relationship("Faculty", back_populates="timetable_entries")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "course_id": self.course_id,
            "course_code": self.course.course_code if self.course else None,
            "course_title": self.course.title if self.course else None,
            "faculty_id": self.faculty_id,
            "faculty_name": (
                (self.faculty.user.full_name or self.faculty.user.username)
                if self.faculty and self.faculty.user
                else None
            ),
            "day_of_week": self.day_of_week,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "classroom": self.classroom,
            "academic_term": self.academic_term,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
