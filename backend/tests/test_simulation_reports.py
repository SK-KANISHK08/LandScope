def test_spatial_intersection_risk_review_and_pdf_report(client, planner_headers, reviewer_headers):
    projects = client.get("/api/projects", headers=planner_headers).json()
    demo_proj = next(p for p in projects if p["project_code"] == "DEMO-NH16-CHN-KVP")
    pid = demo_proj["id"]

    # Save a route passing directly through the seeded Red Hills & Karanodai demo parcels
    route_geojson = {
        "type": "LineString",
        "coordinates": [
            [80.2707, 13.0827],
            [80.1840, 13.1865],
            [80.1610, 13.2520],
            [80.1456, 13.3665],
        ],
    }
    save_route = client.post(
        "/api/routes/save",
        headers=planner_headers,
        json={
            "project_id": pid,
            "route_name": "Test Alignment A",
            "distance_km": 36.4,
            "duration_minutes": 48.0,
            "corridor_width_m": 60.0,
            "route_geojson": route_geojson,
        },
    )
    assert save_route.status_code == 201
    route_id = save_route.json()["id"]

    # Create Scenario A and run Shapely polygon intersection
    sim_res = client.post(
        "/api/simulation/create",
        headers=planner_headers,
        json={
            "project_id": pid,
            "route_id": route_id,
            "scenario_code": "Scenario A",
            "scenario_title": "Primary NH-16 Alignment",
            "corridor_width_m": 60.0,
        },
    )
    assert sim_res.status_code == 201
    sim_data = sim_res.json()
    assert sim_data["affected_parcel_count"] >= 2
    assert sim_data["affected_area_ha"] > 0

    # Risk assessment
    risk_res = client.post("/api/risk/analyse", headers=planner_headers, json={"project_id": pid})
    assert risk_res.status_code == 200
    assert risk_res.json()["risk_category"] in ("LOW", "MEDIUM", "HIGH")

    # Department review update
    revs = client.get(f"/api/departments/project/{pid}/reviews", headers=reviewer_headers).json()
    assert len(revs) > 0
    upd_rev = client.put(
        f"/api/departments/reviews/{revs[0]['id']}",
        headers=reviewer_headers,
        json={
            "review_status": "Observation Submitted",
            "risk_observations": "Verified corridor overlap during automated test.",
        },
    )
    assert upd_rev.status_code == 200

    # Generate and download PDF report
    rpt_res = client.post(
        "/api/reports/generate",
        headers=planner_headers,
        json={"project_id": pid, "report_type": "Final decision-support report"},
    )
    assert rpt_res.status_code == 201
    rpt_id = rpt_res.json()["id"]

    dl_res = client.get(f"/api/reports/{rpt_id}/download", headers=planner_headers)
    assert dl_res.status_code == 200
    assert dl_res.headers["content-type"] == "application/pdf"
    assert dl_res.content[:4] == b"%PDF"