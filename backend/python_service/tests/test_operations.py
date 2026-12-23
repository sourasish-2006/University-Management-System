"""Tests for attendance, assignments, examinations, grading, timetable conflicts, notifications, and analytics."""


def test_attendance_bulk_and_percentage_report(client, seeded_env):
    fh = seeded_env["faculty_headers"]
    sh = seeded_env["student_headers"]
    cid = seeded_env["course_id"]
    sid = seeded_env["student_id"]

    r1 = client.post(
        "/api/attendance/bulk",
        headers=fh,
        json={"course_id": cid, "date": "2026-12-01", "records": [{"student_id": sid, "status": "present"}]},
    )
    assert r1.status_code == 200

    r2 = client.post(
        "/api/attendance",
        headers=fh,
        json={"course_id": cid, "student_id": sid, "date": "2026-12-02", "status": "absent"},
    )
    assert r2.status_code == 201

    report = client.get(f"/api/attendance/report?course_id={cid}", headers=fh)
    assert report.status_code == 200
    assert report.get_json()["overall"]["percentage"] == 50.0

    # Student sees own attendance summary
    mine = client.get("/api/attendance", headers=sh)
    assert mine.status_code == 200
    assert mine.get_json()["summary"]["total"] == 2
    assert mine.get_json()["summary"]["percentage"] == 50.0


def test_assignment_submit_and_grade_flow(client, seeded_env):
    fh = seeded_env["faculty_headers"]
    sh = seeded_env["student_headers"]

    asg = client.post(
        "/api/assignments",
        headers=fh,
        json={
            "course_id": seeded_env["course_id"],
            "title": "Graph Traversal Lab",
            "due_date": "2027-02-01T23:59",
            "max_score": 50,
            "description": "Implement BFS and DFS.",
        },
    )
    assert asg.status_code == 201
    asg_id = asg.get_json()["assignment"]["id"]

    # Student submits assignment
    sub = client.post(
        f"/api/assignments/{asg_id}/submit",
        headers=sh,
        json={"content": "Submitted via GitHub", "submission_url": "https://github.com/example/lab1"},
    )
    assert sub.status_code == 201
    sub_id = sub.get_json()["submission"]["id"]

    # Non-enrolled student cannot submit
    blocked = client.post(
        f"/api/assignments/{asg_id}/submit",
        headers=seeded_env["student2_headers"],
        json={"content": "Sneaky"},
    )
    assert blocked.status_code == 403

    # Faculty grades submission
    graded = client.post(
        f"/api/submissions/{sub_id}/grade",
        headers=fh,
        json={"score": 45, "feedback": "Clean solution!"},
    )
    assert graded.status_code == 200
    assert graded.get_json()["submission"]["status"] == "graded"


def test_examination_grading_and_publication(client, seeded_env):
    fh = seeded_env["faculty_headers"]
    sh = seeded_env["student_headers"]

    exam = client.post(
        "/api/examinations",
        headers=fh,
        json={
            "course_id": seeded_env["course_id"],
            "title": "Final Exam",
            "exam_type": "final",
            "exam_date": "2027-03-10",
            "start_time": "10:00",
            "end_time": "13:00",
            "max_marks": 100,
        },
    )
    assert exam.status_code == 201
    exam_id = exam.get_json()["examination"]["id"]

    # Record marks (86% -> A+, 9.0)
    rec = client.post(
        f"/api/examinations/{exam_id}/results",
        headers=fh,
        json={"student_id": seeded_env["student_id"], "marks_obtained": 86},
    )
    assert rec.status_code == 201
    assert rec.get_json()["result"]["grade"] == "A+"

    # Before publishing, student sees 0 published results
    hidden = client.get("/api/student/me/results", headers=sh)
    assert hidden.status_code == 200
    assert len(hidden.get_json()["results"]) == 0

    # Publish exam results
    pub = client.post(f"/api/examinations/{exam_id}/publish", headers=fh)
    assert pub.status_code == 200

    # After publishing, student sees grade and GPA = 9.0
    visible = client.get("/api/student/me/results", headers=sh)
    assert visible.status_code == 200
    assert len(visible.get_json()["results"]) == 1
    assert visible.get_json()["gpa"] == 9.0


def test_timetable_conflict_detection(client, seeded_env):
    ah = seeded_env["admin_headers"]

    slot1 = client.post(
        "/api/timetable",
        headers=ah,
        json={
            "course_id": seeded_env["course_id"],
            "faculty_id": seeded_env["faculty_id"],
            "day_of_week": "Monday",
            "start_time": "09:00",
            "end_time": "10:30",
            "classroom": "LH-101",
            "academic_term": "2026-27-S1",
        },
    )
    assert slot1.status_code == 201

    # Overlapping slot in same room/time must trigger 409 conflict
    conflict = client.post(
        "/api/timetable",
        headers=ah,
        json={
            "course_id": seeded_env["course_id"],
            "faculty_id": seeded_env["faculty_id"],
            "day_of_week": "Monday",
            "start_time": "10:00",
            "end_time": "11:00",
            "classroom": "LH-101",
            "academic_term": "2026-27-S1",
        },
    )
    assert conflict.status_code == 409
    assert len(conflict.get_json()["conflicts"]) >= 1

    # Back-to-back non-overlapping slot is allowed
    adjacent = client.post(
        "/api/timetable",
        headers=ah,
        json={
            "course_id": seeded_env["course_id"],
            "faculty_id": seeded_env["faculty_id"],
            "day_of_week": "Monday",
            "start_time": "10:30",
            "end_time": "11:30",
            "classroom": "LH-101",
            "academic_term": "2026-27-S1",
        },
    )
    assert adjacent.status_code == 201


def test_notifications_and_real_analytics(client, seeded_env):
    ah = seeded_env["admin_headers"]
    sh = seeded_env["student_headers"]

    notif = client.post(
        "/api/notifications",
        headers=ah,
        json={
            "title": "Holiday Notice",
            "message": "Campus closed on Friday.",
            "target_role": "student",
            "category": "announcement",
        },
    )
    assert notif.status_code == 201
    nid = notif.get_json()["notification"]["id"]

    inbox = client.get("/api/notifications", headers=sh)
    assert inbox.status_code == 200
    assert any(n["id"] == nid for n in inbox.get_json()["items"])

    marked = client.patch(f"/api/notifications/{nid}/read", headers=sh)
    assert marked.status_code == 200
    assert marked.get_json()["notification"]["is_read"] is True

    # Public stats reflect real DB rows
    stats = client.get("/api/public/stats")
    assert stats.status_code == 200
    assert stats.get_json()["students"] == 2
    assert stats.get_json()["faculty"] == 1
    assert stats.get_json()["courses"] == 1
    assert stats.get_json()["departments"] == 1

    # Admin analytics overview
    ov = client.get("/api/analytics/overview", headers=ah)
    assert ov.status_code == 200
    assert ov.get_json()["totals"]["students"] == 2
    assert len(ov.get_json()["recent_activities"]) > 0
