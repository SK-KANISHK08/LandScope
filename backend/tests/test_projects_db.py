def test_project_crud_and_persistence(client, planner_headers):
    create_payload = {
        "name": "Chennai to Kanchipuram Express Corridor",
        "category": "State highways",
        "description": "Pre-acquisition corridor evaluation between Chennai and Kanchipuram.",
        "responsible_department": "Highways Department",
        "infrastructure_type": "4-Lane Divided Highway",
        "corridor_width_m": 45.0,
        "estimated_length_km": 72.0,
        "required_land_area_ha": 180.0,
        "priority": "High",
        "estimated_budget_cr": 540.0,
        "location": {
            "start_location_name": "Chennai, Tamil Nadu, India",
            "destination_location_name": "Kanchipuram, Tamil Nadu, India",
            "start_lat": 13.0827,
            "start_lng": 80.2707,
            "dest_lat": 12.8342,
            "dest_lng": 79.7036,
        },
    }
    create_res = client.post("/api/projects", headers=planner_headers, json=create_payload)
    assert create_res.status_code == 201, create_res.text
    created = create_res.json()
    pid = created["id"]
    assert created["name"] == "Chennai to Kanchipuram Express Corridor"

    # Retrieve after creation (verifies DB persistence)
    get_res = client.get(f"/api/projects/{pid}", headers=planner_headers)
    assert get_res.status_code == 200
    assert get_res.json()["location"]["destination_location_name"] == "Kanchipuram, Tamil Nadu, India"

    # Edit project
    upd_res = client.put(f"/api/projects/{pid}", headers=planner_headers, json={"corridor_width_m": 60.0})
    assert upd_res.status_code == 200
    assert upd_res.json()["corridor_width_m"] == 60.0

    # Delete project
    del_res = client.delete(f"/api/projects/{pid}", headers=planner_headers)
    assert del_res.status_code == 204