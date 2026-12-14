from typing import List, Tuple, Optional, Dict, Any
from pydantic import BaseModel, Field


class GeocodeRequest(BaseModel):
    query: str = Field(..., min_length=2)


class RouteCalculateRequest(BaseModel):
    waypoints: List[Tuple[float, float]] = Field(..., min_length=2)  # [(lat, lng), ...]
    alternative_index: int = 0


class RouteSaveRequest(BaseModel):
    project_id: int
    route_name: str = Field(..., min_length=2)
    routing_source: str = "OSRM (OpenStreetMap Road Network)"
    distance_type: str = "Calculated Road-Network Distance"
    distance_km: float = Field(..., gt=0)
    duration_minutes: float = Field(0.0, ge=0)
    corridor_width_m: float = Field(45.0, gt=0)
    route_geojson: Dict[str, Any]


class ScenarioCreateRequest(BaseModel):
    project_id: int
    route_id: int
    scenario_code: str = Field(..., pattern="^Scenario [A-Z]$")  # Scenario A, Scenario B, Scenario C
    scenario_title: str
    corridor_width_m: float = Field(45.0, gt=0)


class DecisionWeights(BaseModel):
    lower_residential_impact: float = Field(0.25, ge=0, le=1)
    lower_agricultural_impact: float = Field(0.15, ge=0, le=1)
    lower_estimated_cost: float = Field(0.20, ge=0, le=1)
    shorter_route: float = Field(0.10, ge=0, le=1)
    lower_environmental_impact: float = Field(0.15, ge=0, le=1)
    lower_document_risk: float = Field(0.15, ge=0, le=1)


class ScenarioCompareRequest(BaseModel):
    project_id: int
    weights: DecisionWeights = DecisionWeights()