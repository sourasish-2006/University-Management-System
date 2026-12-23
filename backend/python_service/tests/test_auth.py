"""Authentication, session revocation, password policy, and reset flow tests."""


def test_health_check(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.get_json()
    assert body["status"] == "healthy"
    assert body["database"] == "ok"


def test_login_logout_and_token_revocation(client, seeded_env):
    res = client.post(
        "/api/auth/login",
        json={"username": "stu_alice", "password": "StudentPass123", "role": "student"},
    )
    assert res.status_code == 200
    token = res.get_json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.get_json()["user"]["username"] == "stu_alice"
    assert "password_hash" not in me.get_json()["user"]

    logout_res = client.post("/api/auth/logout", headers=headers)
    assert logout_res.status_code == 200

    # Revoked token must be rejected server-side
    after = client.get("/api/auth/me", headers=headers)
    assert after.status_code == 401


def test_invalid_credentials_and_role_mismatch(client, seeded_env):
    bad = client.post("/api/auth/login", json={"username": "stu_alice", "password": "WrongPassword1"})
    assert bad.status_code == 401

    mismatch = client.post(
        "/api/auth/login",
        json={"username": "stu_alice", "password": "StudentPass123", "role": "admin"},
    )
    assert mismatch.status_code == 403


def test_no_default_users_seeded(client):
    res = client.post("/api/auth/login", json={"username": "admin", "password": "password"})
    assert res.status_code == 401


def test_legacy_forgot_password_endpoint_disabled(client, seeded_env):
    res = client.post("/api/user/forgot-password", json={"username": "admin_test", "new_password": "HackedPassword1"})
    assert res.status_code == 410


def test_token_based_password_reset_flow(client, seeded_env):
    req = client.post("/api/auth/forgot-password", json={"username": "stu_alice"})
    assert req.status_code == 200
    reset_token = req.get_json()["dev_reset_token"]

    # Confirm reset with strong password
    confirm = client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "new_password": "NewStrongPass99"},
    )
    assert confirm.status_code == 200

    # Previous JWT invalidated via token_version bump
    old_me = client.get("/api/auth/me", headers=seeded_env["student_headers"])
    assert old_me.status_code == 401

    # Old token cannot be reused
    reuse = client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "new_password": "AnotherPassword99"},
    )
    assert reuse.status_code == 400

    # Login succeeds with new password
    new_login = client.post(
        "/api/auth/login",
        json={"username": "stu_alice", "password": "NewStrongPass99"},
    )
    assert new_login.status_code == 200


def test_change_password_requires_current_password(client, seeded_env):
    bad = client.post(
        "/api/auth/change-password",
        headers=seeded_env["student_headers"],
        json={"current_password": "WrongPassword1", "new_password": "NewValidPassword2"},
    )
    assert bad.status_code == 401

    weak = client.post(
        "/api/auth/change-password",
        headers=seeded_env["student_headers"],
        json={"current_password": "StudentPass123", "new_password": "short"},
    )
    assert weak.status_code == 400


def test_student_signup_success_and_dashboard_access(client, seeded_env):
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Maya Lin",
            "username": "maya.lin",
            "email": "maya@test.edu",
            "password": "StrongPassword1",
            "department_id": seeded_env["dept_id"],
            "program": "B.Tech CSE",
            "semester": 2,
        },
    )
    assert res.status_code == 201
    body = res.get_json()
    assert body["user"]["role"] == "student"
    assert body["student_profile"]["registration_number"].startswith("UOS-")
    assert "password_hash" not in body["user"]

    headers = {"Authorization": f"Bearer {body['access_token']}"}
    dash = client.get("/api/student/dashboard", headers=headers)
    assert dash.status_code == 200
    assert dash.get_json()["student"]["registration_number"] == body["student_profile"]["registration_number"]

    # Duplicate username or email rejected
    dup_user = client.post(
        "/api/auth/register",
        json={
            "full_name": "Maya Dup",
            "username": "maya.lin",
            "email": "other@test.edu",
            "password": "StrongPassword1",
        },
    )
    assert dup_user.status_code == 409

    dup_email = client.post(
        "/api/auth/register",
        json={
            "full_name": "Maya Dup2",
            "username": "maya.lin2",
            "email": "maya@test.edu",
            "password": "StrongPassword1",
        },
    )
    assert dup_email.status_code == 409


def test_signup_blocks_privilege_escalation_and_weak_passwords(client):
    for bad_role in ("admin", "faculty"):
        res = client.post(
            "/api/auth/register",
            json={
                "full_name": "Sneaky User",
                "username": f"sneaky_{bad_role}",
                "email": f"sneaky_{bad_role}@test.edu",
                "password": "StrongPassword1",
                "role": bad_role,
            },
        )
        assert res.status_code == 403

    weak = client.post(
        "/api/auth/register",
        json={
            "full_name": "Weak User",
            "username": "weak_user",
            "email": "weak@test.edu",
            "password": "short",
        },
    )
    assert weak.status_code == 400
