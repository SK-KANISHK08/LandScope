import http
from typing import Dict, Any, List
import httpx2

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "LANDSCOPE-AI-PreAcquisition-Planner/1.0"


async def geocode_location(query: str, limit: int = 5) -> List[Dict[str, Any]]:
    """
    Resolves a place name via OpenStreetMap Nominatim and validates coordinates.
    Raises RuntimeError with an actionable message if the service fails or returns no results.
    """
    cleaned = query.strip()
    if len(cleaned) < 2:
        raise ValueError("Location query must be at least 2 characters.")

    params = {
        "q": cleaned,
        "format": "jsonv2",
        "addressdetails": 1,
        "limit": limit,
    }
    headers = {"User-Agent": USER_AGENT}

    try:
        async with http.AsyncClient(timeout=12.0) as client:
            resp = await client.get(NOMINATIM_URL, params=params, headers=headers)
            resp.raise_for_status()
            raw_results = resp.json()
    except http.HTTPError as exc:
        raise RuntimeError(f"Geocoding service unreachable: {exc}") from exc

    if not raw_results:
        raise ValueError(f"No geographic coordinates found for '{cleaned}'. Refine the town, taluk, or state name.")

    validated: List[Dict[str, Any]] = []
    for item in raw_results:
        lat = float(item["lat"])
        lng = float(item["lon"])
        if not (-90.0 <= lat <= 90.0 and -180.0 <= lng <= 180.0):
            continue
        validated.append({
            "display_name": item.get("display_name", cleaned),
            "lat": round(lat, 6),
            "lng": round(lng, 6),
            "place_type": item.get("type", "place"),
            "source": "OpenStreetMap Nominatim",
        })

    if not validated:
        raise ValueError(f"Returned coordinates for '{cleaned}' failed range validation.")
    return validated