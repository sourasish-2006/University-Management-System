"""UniversityOS SQLAlchemy model exports."""

from backend.python_service.extensions import db
from backend.python_service.models.academic import (
    Course,
    Department,
    Enrollment,
    Faculty,
    Student,
    course_prerequisites,
)
from backend.python_service.models.content import (
    ActivityLog,
    LandingPageItem,
    LandingPageSection,
    Notification,
    ResultCircular,
    StudentResult,
)
from backend.python_service.models.operations import (
    Assignment,
    Attendance,
    Examination,
    ExaminationResult,
    Submission,
    Timetable,
)
from backend.python_service.models.user import VALID_ROLES, RevokedToken, User, utcnow

__all__ = [
    "db",
    "utcnow",
    "VALID_ROLES",
    "User",
    "RevokedToken",
    "Department",
    "Student",
    "Faculty",
    "Course",
    "Enrollment",
    "course_prerequisites",
    "Attendance",
    "Assignment",
    "Submission",
    "Examination",
    "ExaminationResult",
    "Timetable",
    "LandingPageSection",
    "LandingPageItem",
    "ResultCircular",
    "StudentResult",
    "Notification",
    "ActivityLog",
]
