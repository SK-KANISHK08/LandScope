def test_login_and_me(client, admin_headers):
    res = client.get("/api/auth/me", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["email"] == "admin@landscope.gov.in"
    assert data["role_name"] == "Administrator"


def test_invalid_login_rejected(client):
    res = client.post("/api/auth/login", json={"email": "admin@landscope.gov.in", "password": "WrongPassword"})
    assert res.status_code == 401


def test_backend_rbac_enforced(client, reviewer_headers, admin_headers):
    # Department Reviewer must be blocked from listing/managing all users (Admin-only)
    res_users = client.get("/api/auth/users", headers=reviewer_headers)
    assert res_users.status_code == 403

    # Department Reviewer must be blocked from creating infrastructure projects
    res_proj = client.post(
        "/api/projects",
        headers=reviewer_headers,
        json={
            "name": "Unauthorized Project Attempt",
            "category": "National highways",
            "responsible_department": "Highways Department",
            "infrastructure_type": "Highway",
            "location": {
                "start_location_name": "Chennai",
                "destination_location_name": "Kavaraipettai",
                "start_lat": 13.0827,
                "start_lng": 80.2707,
                "dest_lat": 13.3665,
                "dest_lng": 80.1456,
            },
        },
    )
    assert res_proj.status_code == 403

    # Administrator succeeds on user listing
    ok_users = client.get("/api/auth/users", headers=admin_headers)
    assert ok_users.status_code == 200