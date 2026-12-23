"""Server-side RBAC and IDOR protection tests."""


def test_unauthenticated_requests_blocked(client, seeded_env):
    assert client.post("/api/departments", json={"name": "Rogue Dept"}).status_code == 401
    assert client.post(
        "/api/courses",
        json={"course_code": "X1", "title": "X", "credits": 3, "department_id": seeded_env["dept_id"]},
    ).status_code == 401
    assert client.get("/api/students").status_code == 401
    assert client.get("/api/analytics/overview").status_code == 401
    assert client.post("/api/admin/landing-content/section", json={"title": "Hacked"}).status_code == 401
    assert client.post(
        "/api/faculty/results",
        json={"parent_level": "UG", "program": "BSc", "title": "X", "result_link": "https://example.com"},
    ).status_code == 401
    assert client.get("/api/student/results/REG-001").status_code == 401


def test_student_cannot_access_admin_or_faculty_endpoints(client, seeded_env):
    h = seeded_env["student_headers"]
    assert client.post("/api/departments", headers=h, json={"name": "Math"}).status_code == 403
    assert client.get("/api/admin/users", headers=h).status_code == 403
    assert client.get("/api/analytics/overview", headers=h).status_code == 403
    assert client.get("/api/students", headers=h).status_code == 403
    assert client.post(
        "/api/faculty/results",
        headers=h,
        json={"parent_level": "UG", "program": "BSc", "title": "X", "result_link": "https://example.com"},
    ).status_code == 403


def test_student_cannot_view_another_students_data(client, seeded_env):
    h2 = seeded_env["student2_headers"]
    # Bob cannot fetch Alice's student profile
    res_profile = client.get(f"/api/students/{seeded_env['student_id']}", headers=h2)
    assert res_profile.status_code == 403

    # Bob cannot fetch Alice's legacy results
    res_legacy = client.get("/api/student/results/REG-001", headers=h2)
    assert res_legacy.status_code == 403

    # Alice can fetch her own
    assert client.get("/api/student/results/REG-001", headers=seeded_env["student_headers"]).status_code == 200


def test_profile_update_ignores_client_user_id_and_blocks_role_escalation(client, seeded_env):
    h = seeded_env["student_headers"]
    # Attempting role escalation fails with 400
    esc = client.patch("/api/auth/me", headers=h, json={"role": "admin"})
    assert esc.status_code == 400

    # Supplying admin's user_id in legacy endpoint must ONLY update authenticated student
    upd = client.post(
        "/api/user/update",
        headers=h,
        json={"user_id": seeded_env["admin_id"], "full_name": "Alice Updated"},
    )
    assert upd.status_code == 200
    assert upd.get_json()["user"]["id"] == seeded_env["student_user_id"]
    assert upd.get_json()["user"]["full_name"] == "Alice Updated"


def test_faculty_cannot_access_admin_endpoints(client, seeded_env):
    fh = seeded_env["faculty_headers"]
    assert client.get("/api/analytics/overview", headers=fh).status_code == 403
    assert client.post("/api/departments", headers=fh, json={"name": "Physics"}).status_code == 403
    assert client.delete(f"/api/students/{seeded_env['student_id']}", headers=fh).status_code == 403


def test_xss_urls_rejected_by_validators(client, seeded_env):
    ah = seeded_env["admin_headers"]
    sec = client.post("/api/admin/landing-content/section", headers=ah, json={"title": "Links", "order": 1})
    assert sec.status_code == 201
    sec_id = sec.get_json()["section"]["id"]

    bad_item = client.post(
        "/api/admin/landing-content/item",
        headers=ah,
        json={"title": "Evil", "link": "javascript:alert(1)", "section_id": sec_id},
    )
    assert bad_item.status_code == 400

    bad_result = client.post(
        "/api/faculty/results",
        headers=seeded_env["faculty_headers"],
        json={"parent_level": "UG", "program": "BSc", "title": "Bad", "result_link": "javascript:alert(1)"},
    )
    assert bad_result.status_code == 400


def test_security_headers_present(client):
    res = client.get("/api/health")
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert "Content-Security-Policy" in res.headers
