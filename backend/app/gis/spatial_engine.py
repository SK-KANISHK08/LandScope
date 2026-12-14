import json
import math
from typing import Dict, Any, List, Tuple
from shapely.geometry import shape, mapping, LineString, Polygon
from shapely.ops import transform
from pyproj import Transformer

# WGS84 (EPSG:4326) <-> UTM Zone 44N (EPSG:32644, covers Tamil Nadu / South India accurately in meters)
_to_meters = Transformer.from_crs("EPSG:4326", "EPSG:32644", always_xy=True).transform
_to_wgs84 = Transformer.from_crs("EPSG:32644", "EPSG:4326", always_xy=True).transform


def parse_geojson_geom(geojson_str: str):
    data = json.loads(geojson_str)
    if data.get("type") == "Feature":
        data = data["geometry"]
    return shape(data)


def compute_area_sqm_and_centroid(geojson_str: str) -> Tuple[float, float, float]:
    """Returns (area_sqm, centroid_lat, centroid_lng) using metric projection."""
    geom = parse_geojson_geom(geojson_str)
    metric_geom = transform(_to_meters, geom)
    area_sqm = round(float(metric_geom.area), 2)
    c = geom.centroid
    return area_sqm, round(float(c.y), 6), round(float(c.x), 6)


def create_corridor_buffer_geojson(route_geojson_str: str, width_meters: float) -> str:
    """Creates a true metric corridor buffer polygon around a LineString route."""
    geom = parse_geojson_geom(route_geojson_str)
    metric_line = transform(_to_meters, geom)
    half_width = max(width_meters / 2.0, 5.0)
    metric_buffer = metric_line.buffer(half_width, cap_style=2)
    wgs_buffer = transform(_to_wgs84, metric_buffer)
    return json.dumps(mapping(wgs_buffer))


def calculate_polygon_intersection_sqm(poly_a_geojson: str, poly_b_geojson: str) -> float:
    """Computes exact spatial intersection area in square meters between two GeoJSON polygons."""
    geom_a = parse_geojson_geom(poly_a_geojson)
    geom_b = parse_geojson_geom(poly_b_geojson)
    if not geom_a.intersects(geom_b):
        return 0.0
    inter = geom_a.intersection(geom_b)
    if inter.is_empty:
        return 0.0
    metric_inter = transform(_to_meters, inter)
    return round(float(metric_inter.area), 2)