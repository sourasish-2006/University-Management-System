"""CRUD tests for departments, courses, students, and faculty."""


def test_department_crud_and_delete_protection(client, seeded_env):
    ah = seeded_env["admin_headers"]

    create = client.post(
        "/api/departments",
        headers=ah,
        json={"code": "ECE", "name": "Electronics", "head_of_department": "Dr. Tesla"},
    )
    assert create.status_code == 201
    dept_id = create.get_json()["department"]["id"]

    # Duplicate blocked
    dup = client.post("/api/departments", headers=ah, json={"name": "Electronics"})
    assert dup.status_code == 409

    # Update
    upd = client.patch(f"/api/departments/{dept_id}", headers=ah, json={"head_of_department": "Dr. Maxwell"})
    assert upd.status_code == 200
    assert upd.get_json()["department"]["head_of_department"] == "Dr. Maxwell"

    # Deleting department with assigned courses must fail
    in_use = client.delete(f"/api/departments/{seeded_env['dept_id']}", headers=ah)
    assert in_use.status_code == 409

    # Empty department can be deleted
    assert client.delete(f"/api/departments/{dept_id}", headers=ah).status_code == 200


def test_course_crud_and_prerequisites(client, seeded_env):
    ah = seeded_env["admin_headers"]

    c2 = client.post(
        "/api/courses",
        headers=ah,
        json={
            "course_code": "CS202",
            "title": "Operating Systems",
            "credits": 4,
            "department_id": seeded_env["dept_id"],
            "faculty_id": seeded_env["faculty_id"],
            "prerequisite_ids": [seeded_env["course_id"]],
        },
    )
    assert c2.status_code == 201
    course2_id = c2.get_json()["course"]["id"]
    assert len(c2.get_json()["course"]["prerequisites"]) == 1

    # Self-prerequisite blocked
    self_pre = client.patch(
        f"/api/courses/{course2_id}",
        headers=ah,
        json={"prerequisite_ids": [course2_id]},
    )
    assert self_pre.status_code == 400

    # Non-integer credits returns 400 (never 500)
    bad_credits = client.post(
        "/api/courses",
        headers=ah,
        json={"course_code": "CS999", "title": "Bad", "credits": "abc", "department_id": seeded_env["dept_id"]},
    )
    assert bad_credits.status_code == 400


def test_student_and_faculty_crud_with_pagination(client, seeded_env):
    ah = seeded_env["admin_headers"]

    stu = client.post(
        "/api/students",
        headers=ah,
        json={
            "username": "stu_charlie",
            "password": "StrongPassword9",
            "registration_number": "REG-003",
            "full_name": "Charlie Brown",
            "email": "charlie@test.edu",
            "department_id": seeded_env["dept_id"],
            "program": "B.Tech CSE",
            "semester": 2,
        },
    )
    assert stu.status_code == 201
    sid = stu.get_json()["student"]["id"]

    # Search & pagination
    lst = client.get("/api/students?search=Charlie&page=1&per_page=10", headers=ah)
    assert lst.status_code == 200
    assert lst.get_json()["pagination"]["total"] == 1

    # Enroll in course
    enr = client.post(
        f"/api/students/{sid}/enrollments",
        headers=ah,
        json={"course_id": seeded_env["course_id"], "academic_term": "2026-27-S1"},
    )
    assert enr.status_code == 201
    enr_id = enr.get_json()["enrollment"]["id"]

    # Duplicate enrollment blocked
    dup_enr = client.post(
        f"/api/students/{sid}/enrollments",
        headers=ah,
        json={"course_id": seeded_env["course_id"], "academic_term": "2026-27-S1"},
    )
    assert dup_enr.status_code == 409

    assert client.delete(f"/api/students/{sid}/enrollments/{enr_id}", headers=ah).status_code == 200
    assert client.delete(f"/api/students/{sid}", headers=ah).status_code == 200
