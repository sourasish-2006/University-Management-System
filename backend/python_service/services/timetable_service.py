"""Timetable scheduling and conflict detection service."""

from backend.python_service.models import Timetable


def _times_overlap(start_a: str, end_a: str, start_b: str, end_b: str) -> bool:
    """Return True if two HH:MM intervals strictly overlap."""
    return start_a < end_b and start_b < end_a


def find_timetable_conflicts(
    day_of_week: str,
    start_time: str,
    end_time: str,
    classroom: str,
    academic_term: str,
    course_id: int,
    faculty_id: int | None = None,
    exclude_id: int | None = None,
) -> list[dict]:
    """Detect classroom, faculty, and course scheduling conflicts."""
    query = Timetable.query.filter_by(day_of_week=day_of_week, academic_term=academic_term)
    if exclude_id is not None:
        query = query.filter(Timetable.id != exclude_id)

    conflicts = []
    classroom_norm = classroom.strip().lower()

    for slot in query.all():
        if not _times_overlap(start_time, end_time, slot.start_time, slot.end_time):
            continue

        reasons = []
        if slot.classroom.strip().lower() == classroom_norm:
            reasons.append(f"Classroom '{classroom}' is already booked")
        if faculty_id is not None and slot.faculty_id == faculty_id:
            reasons.append("Assigned faculty already has a class during this slot")
        if slot.course_id == course_id:
            reasons.append("Course is already scheduled during this slot")

        if reasons:
            conflicts.append(
                {
                    "conflicting_slot_id": slot.id,
                    "course_code": slot.course.course_code if slot.course else None,
                    "classroom": slot.classroom,
                    "time": f"{slot.start_time}-{slot.end_time}",
                    "reasons": reasons,
                }
            )
    return conflicts
