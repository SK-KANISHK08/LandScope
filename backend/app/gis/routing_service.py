import http
from typing import List, Tuple, Dict, Any
import httpx2

OSRM_BASE_URL = "https://router.project-osrm.org/route/v1/driving"


async def calculate_road_route(
    waypoints: List[Tuple[float, float]],
    alternative_index: int = 0,
) -> Dict[str, Any]:
    """
    Calculates a road-network route via OSRM for ordered (lat, lng) waypoints.
    Never substitutes straight-line Euclidean distance as road distance.
    """
    if len(waypoints) < 2:
        raise ValueError("At least a start location and destination location are required.")

    for lat, lng in waypoints:
        if not (-90.0 <= lat <= 90.0 and -180.0 <= lng <= 180.0):
            raise ValueError(f"Invalid coordinate pair: ({lat}, {lng}).")

    # OSRM expects semicolon-separated lng,lat pairs
    coord_str = ";".join(f"{lng},{lat}" for lat, lng in waypoints)
    url = f"{OSRM_BASE_URL}/{coord_str}"
    params = {
        "overview": "full",
        "geometries": "geojson",
        "alternatives": "true",
        "steps": "false",
    }

    try:
        async with http.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
    except http.HTTPError as exc:
        raise RuntimeError(
            f"OSRM road-routing service is currently unavailable ({exc}). Selected locations have been retained."
        ) from exc

    if data.get("code") != "Ok" or not data.get("routes"):
        raise RuntimeError(
            f"OSRM could not compute a road-network path between the selected coordinates (code: {data.get('code')})."
        )

    routes = data["routes"]
    chosen = routes[min(alternative_index, len(routes) - 1)]
    distance_km = round(float(chosen["distance"]) / 1000.0, 3)
    duration_min = round(float(chosen["duration"]) / 60.0, 1)

    return {
        "distance_km": distance_km,
        "duration_minutes": duration_min,
        "distance_type": "Calculated Road-Network Distance",
        "routing_source": "OSRM (OpenStreetMap Road Network)",
        "alternatives_available": len(routes),
        "geometry": chosen["geometry"],  # GeoJSON LineString
    }