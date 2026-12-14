import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.permissions import get_current_user, require_roles, ROLE_ADMIN, ROLE_PLANNER, ROLE_GIS_OFFICER
from app.core.audit import log_audit
from app.models.user_models import User
from app.models.project_models import Project
from app.models.gis_route_models import ProposedRoute
from app.schemas.route_sim_schema import GeocodeRequest, RouteCalculateRequest, RouteSaveRequest
from app.gis.geocoding_service import geocode_location
from app.gis.routing_service import calculate_road_route
from app.gis.spatial_engine import create_corridor_buffer_geojson

router = APIRouter(prefix="/routes", tags=["Geocoding & Road Routing"])


def _serialize_route(r: ProposedRoute) -> dict:
    return {
        "id": r.id,
        "project_id": r.project_id,
        "route_name": r.route_name,
        "routing_source": r.routing_source,
        "distance_type": r.distance_type,
        "distance_km": r.distance_km,
        "duration_minutes": r.duration_minutes,
        "corridor_width_m": r.corridor_width_m,
        "route_geojson": json.loads(r.route_geojson),
        "corridor_buffer_geojson": json.loads(r.corridor_buffer_geojson) if r.corridor_buffer_geojson else None,
        "created_at": str(r.created_at),
    }


@router.post("/geocode")
async def geocode_endpoint(
    payload: GeocodeRequest,
    _: User = Depends(get_current_user),
):
    try:
        results = await geocode_location(payload.query)
        return {"query": payload.query, "results": results}
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except RuntimeError as re_err:
        raise HTTPException(status_code=503, detail=str(re_err))


@router.post("/calculate")
async def calculate_route_endpoint(
    payload: RouteCalculateRequest,
    _: User = Depends(get_current_user),
):
    try:
        result = await calculate_road_route(payload.waypoints, payload.alternative_index)
        return result
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except RuntimeError as re_err:
        raise HTTPException(status_code=503, detail=str(re_err))


@router.post("/save", status_code=status.HTTP_201_CREATED)
def save_route(
    payload: RouteSaveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_PLANNER, ROLE_GIS_OFFICER])),
):
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    route_str = json.dumps(payload.route_geojson)
    buffer_str = create_corridor_buffer_geojson(route_str, payload.corridor_width_m)

    route = ProposedRoute(
        project_id=payload.project_id,
        route_name=payload.route_name,
        routing_source=payload.routing_source,
        distance_type=payload.distance_type,
        distance_km=payload.distance_km,
        duration_minutes=payload.duration_minutes,
        corridor_width_m=payload.corridor_width_m,
        route_geojson=route_str,
        corridor_buffer_geojson=buffer_str,
        created_by=current_user.id,
    )
    db.add(route)
    db.commit()
    db.refresh(route)
    log_audit(db, current_user.id, "ROUTE_SAVED", "proposed_routes", route.id, {"name": route.route_name})
    return _serialize_route(route)


@router.get("/project/{project_id}")
def list_project_routes(
    project_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    routes = db.query(ProposedRoute).filter(ProposedRoute.project_id == project_id).all()
    return [_serialize_route(r) for r in routes]


@router.get("/{route_id}")
def get_route(
    route_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    r = db.query(ProposedRoute).filter(ProposedRoute.id == route_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Route not found")
    return _serialize_route(r)


@router.delete("/{route_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_route(
    route_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_PLANNER])),
):
    r = db.query(ProposedRoute).filter(ProposedRoute.id == route_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Route not found")
    db.delete(r)
    db.commit()
    log_audit(db, current_user.id, "ROUTE_DELETED", "proposed_routes", route_id)
    return None