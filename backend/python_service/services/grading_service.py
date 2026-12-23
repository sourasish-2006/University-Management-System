"""Grade calculation and GPA computation utilities."""


def compute_grade(marks_obtained: float, max_marks: float) -> tuple[str, float]:
    """Convert marks to a letter grade and 10-point grade point scale."""
    if max_marks <= 0:
        return "F", 0.0
    pct = (marks_obtained / max_marks) * 100.0
    if pct >= 90:
        return "O", 10.0
    if pct >= 80:
        return "A+", 9.0
    if pct >= 70:
        return "A", 8.0
    if pct >= 60:
        return "B+", 7.0
    if pct >= 50:
        return "B", 6.0
    if pct >= 40:
        return "C", 5.0
    if pct >= 35:
        return "D", 4.0
    return "F", 0.0


def compute_gpa(results: list) -> float:
    """Compute credit-weighted GPA from ExaminationResult ORM rows."""
    total_credits = 0
    weighted_points = 0.0
    for r in results:
        exam = getattr(r, "examination", None)
        course = getattr(exam, "course", None) if exam else None
        credits = course.credits if course else 0
        if credits > 0:
            total_credits += credits
            weighted_points += r.grade_points * credits
    if total_credits == 0:
        return 0.0
    return round(weighted_points / total_credits, 2)
