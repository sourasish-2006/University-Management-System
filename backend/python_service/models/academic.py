"""Core academic structure models: Department, Student, Faculty, Course, Enrollment."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy.orm import Mapped, relationship

from backend.python_service.extensions import BaseModel, db
from backend.python_service.models.user import TimestampMixin, User, utcnow

if TYPE_CHECKING:
    from backend.python_service.models.operations import (
        Assignment,
        Attendance,
        Examination,
        ExaminationResult,
        Submission,
        Timetable,
    )

course_prerequisites = db.Table(
    "course_prerequisites",
    db.Column(
        "course_id",
        db.Integer,
        db.ForeignKey("courses.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    db.Column(
        "prerequisite_id",
        db.Integer,
        db.ForeignKey("courses.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Department(TimestampMixin, BaseModel):
    __tablename__ = "departments"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), nullable=True, unique=True, index=True)
    name = db.Column(db.String(100), nullable=False, unique=True, index=True)
    description = db.Column(db.Text, nullable=True)
    head_of_department = db.Column(db.String(120), nullable=True)

    courses: Mapped[list[Course]] = relationship("Course", back_populates="department", lazy=True)
    students: Mapped[list[Student]] = relationship("Student", back_populates="department", lazy=True)
    faculty_members: Mapped[list[Faculty]] = relationship("Faculty", back_populates="department", lazy=True)

    def to_dict(self, include_counts: bool = False) -> dict:
        data = {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "description": self.description,
            "head_of_department": self.head_of_department,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_counts:
            data["course_count"] = len(self.courses)
            data["student_count"] = len(self.students)
            data["faculty_count"] = len(self.faculty_members)
        return data


class Student(TimestampMixin, BaseModel):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    registration_number = db.Column(db.String(50), nullable=False, unique=True, index=True)
    department_id = db.Column(
        db.Integer, db.ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True
    )
    program = db.Column(db.String(100), nullable=True)
    semester = db.Column(db.Integer, nullable=False, default=1)
    admission_year = db.Column(db.Integer, nullable=True)
    phone = db.Column(db.String(30), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="active")

    user: Mapped[User | None] = relationship("User", back_populates="student_profile")
    department: Mapped[Department | None] = relationship("Department", back_populates="students")
    enrollments: Mapped[list[Enrollment]] = relationship(
        "Enrollment", back_populates="student", cascade="all, delete-orphan", lazy=True
    )
    attendance_records: Mapped[list[Attendance]] = relationship(
        "Attendance", back_populates="student", cascade="all, delete-orphan", lazy=True
    )
    submissions: Mapped[list[Submission]] = relationship(
        "Submission", back_populates="student", cascade="all, delete-orphan", lazy=True
    )
    exam_results: Mapped[list[ExaminationResult]] = relationship(
        "ExaminationResult", back_populates="student", cascade="all, delete-orphan", lazy=True
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "username": self.user.username if self.user else None,
            "full_name": (self.user.full_name or self.user.username) if self.user else None,
            "email": self.user.email if self.user else None,
            "is_active": self.user.is_active if self.user else None,
            "registration_number": self.registration_number,
            "department_id": self.department_id,
            "department_name": self.department.name if self.department else None,
            "program": self.program,
            "semester": self.semester,
            "admission_year": self.admission_year,
            "phone": self.phone,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Faculty(TimestampMixin, BaseModel):
    __tablename__ = "faculty"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    employee_id = db.Column(db.String(50), nullable=False, unique=True, index=True)
    department_id = db.Column(
        db.Integer, db.ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True
    )
    designation = db.Column(db.String(100), nullable=True)
    specialization = db.Column(db.String(150), nullable=True)
    office_location = db.Column(db.String(100), nullable=True)
    phone = db.Column(db.String(30), nullable=True)

    user: Mapped[User | None] = relationship("User", back_populates="faculty_profile")
    department: Mapped[Department | None] = relationship("Department", back_populates="faculty_members")
    courses: Mapped[list[Course]] = relationship("Course", back_populates="faculty", lazy=True)
    timetable_entries: Mapped[list[Timetable]] = relationship(
        "Timetable", back_populates="faculty", lazy=True
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "username": self.user.username if self.user else None,
            "full_name": (self.user.full_name or self.user.username) if self.user else None,
            "email": self.user.email if self.user else None,
            "is_active": self.user.is_active if self.user else None,
            "employee_id": self.employee_id,
            "department_id": self.department_id,
            "department_name": self.department.name if self.department else None,
            "designation": self.designation,
            "specialization": self.specialization,
            "office_location": self.office_location,
            "phone": self.phone,
            "assigned_course_count": len(self.courses),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Course(TimestampMixin, BaseModel):
    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True)
    course_code = db.Column(db.String(20), nullable=False, unique=True, index=True)
    title = db.Column(db.String(150), nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    credits = db.Column(db.Integer, nullable=False)
    semester = db.Column(db.Integer, nullable=True)
    department_id = db.Column(
        db.Integer, db.ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    faculty_id = db.Column(
        db.Integer, db.ForeignKey("faculty.id", ondelete="SET NULL"), nullable=True, index=True
    )

    department: Mapped[Department | None] = relationship("Department", back_populates="courses")
    faculty: Mapped[Faculty | None] = relationship("Faculty", back_populates="courses")
    prerequisites: Mapped[list[Course]] = relationship(
        "Course",
        secondary=course_prerequisites,
        primaryjoin=id == course_prerequisites.c.course_id,
        secondaryjoin=id == course_prerequisites.c.prerequisite_id,
        backref="required_for",
    )
    enrollments: Mapped[list[Enrollment]] = relationship(
        "Enrollment", back_populates="course", cascade="all, delete-orphan", lazy=True
    )
    attendance_records: Mapped[list[Attendance]] = relationship(
        "Attendance", back_populates="course", cascade="all, delete-orphan", lazy=True
    )
    assignments: Mapped[list[Assignment]] = relationship(
        "Assignment", back_populates="course", cascade="all, delete-orphan", lazy=True
    )
    examinations: Mapped[list[Examination]] = relationship(
        "Examination", back_populates="course", cascade="all, delete-orphan", lazy=True
    )
    timetable_entries: Mapped[list[Timetable]] = relationship(
        "Timetable", back_populates="course", cascade="all, delete-orphan", lazy=True
    )

    def to_dict(self, include_prereqs: bool = True) -> dict:
        data = {
            "id": self.id,
            "course_code": self.course_code,
            "title": self.title,
            "description": self.description,
            "credits": self.credits,
            "semester": self.semester,
            "department_id": self.department_id,
            "department_name": self.department.name if self.department else None,
            "faculty_id": self.faculty_id,
            "faculty_name": (
                (self.faculty.user.full_name or self.faculty.user.username)
                if self.faculty and self.faculty.user
                else None
            ),
            "enrolled_count": len(self.enrollments),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_prereqs:
            data["prerequisites"] = [
                {"id": p.id, "course_code": p.course_code, "title": p.title}
                for p in self.prerequisites
            ]
        return data


class Enrollment(TimestampMixin, BaseModel):
    __tablename__ = "enrollments"
    __table_args__ = (
        db.UniqueConstraint(
            "student_id", "course_id", "academic_term", name="uq_enrollment_student_course_term"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(
        db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id = db.Column(
        db.Integer, db.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    academic_term = db.Column(db.String(30), nullable=False, default="2026-27-S1")
    status = db.Column(db.String(20), nullable=False, default="enrolled")
    enrolled_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    student: Mapped[Student | None] = relationship("Student", back_populates="enrollments")
    course: Mapped[Course | None] = relationship("Course", back_populates="enrollments")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "student_id": self.student_id,
            "student_name": (
                (self.student.user.full_name or self.student.user.username)
                if self.student and self.student.user
                else None
            ),
            "registration_number": self.student.registration_number if self.student else None,
            "course_id": self.course_id,
            "course_code": self.course.course_code if self.course else None,
            "course_title": self.course.title if self.course else None,
            "credits": self.course.credits if self.course else None,
            "academic_term": self.academic_term,
            "status": self.status,
            "enrolled_at": self.enrolled_at.isoformat() if self.enrolled_at else None,
        }
