import pytest

CRITICAL_CORRIDORS = [
    {
        "name": "Chennai to Kavaraipettai Corridor Test",
        "start": "Chennai, Tamil Nadu, India",
        "dest": "Kavaraipettai, Tamil Nadu, India",
        "start_lat": 13.0827,
        "start_lng": 80.2707,
        "dest_lat": 13.3665,
        "dest_lng": 80.1456,
        "expected_dest_lat_range": (13.30, 13.45),
        "expected_dest_lng_range": (80.08, 80.22),
    },
    {
        "name": "Chennai to Kanchipuram Corridor Test",
        "start": "Chennai, Tamil Nadu, India",
        "dest": "Kanchipuram, Tamil Nadu, India",
        "start_lat": 13.0827,
        "start_lng": 80.2707,
        "dest_lat": 12.8342,
        "dest_lng": 79.7036,
        "expected_dest_lat_range": (12.78, 12.90),
        "expected_dest_lng_range": (79.65, 79.78),
    },
    {
        "name": "Chennai to Vellore Corridor Test",
        "start": "Chennai, Tamil Nadu, India",
        "dest": "Vellore, Tamil Nadu, India",
        "start_lat": 13.0827,
        "start_lng": 80.2707,
        "dest_lat": 12.9165,
        "dest_lng": 79.1325,
        "expected_dest_lat_range": (12.85, 12.98),
        "expected_dest_lng_range": (79.05, 79.22),
    },
]


@pytest.mark.parametrize("corridor", CRITICAL_CORRIDORS)
def test_critical_corridor_coordinates_and_isolation(client, planner_headers, corridor):
    res = client.post(
        "/api/projects",
        headers=planner_headers,
        json={
            "name": corridor["name"],
            "category": "National highways",
            "responsible_department": "Highways Department",
            "infrastructure_type": "Highway Corridor",
            "corridor_width_m": 45.0,
            "location": {
                "start_location_name": corridor["start"],
                "destination_location_name": corridor["dest"],
                "start_lat": corridor["start_lat"],
                "start_lng": corridor["start_lng"],
                "dest_lat": corridor["dest_lat"],
                "dest_lng": corridor["dest_lng"],
            },
        },
    )
    assert res.status_code == 201
    proj = res.json()

    gis_res = client.get(f"/api/gis/layers?project_id={proj['id']}", headers=planner_headers)
    assert gis_res.status_code == 200
    gis = gis_res.json()

    loc = gis["location"]
    lat_min, lat_max = corridor["expected_dest_lat_range"]
    lng_min, lng_max = corridor["expected_dest_lng_range"]
    assert lat_min <= loc["dest_lat"] <= lat_max
    assert lng_min <= loc["dest_lng"] <= lng_max

    # Verify project isolation: newly created project must NOT inherit parcels or routes from Chennai-Kavaraipettai demo
    assert len(gis["layers"]["cadastral_parcels"]["features"]) == 0
    assert len(gis["layers"]["proposed_routes"]["features"]) == 0

    # Cleanup test project
    client.delete(f"/api/projects/{proj['id']}", headers=planner_headers)