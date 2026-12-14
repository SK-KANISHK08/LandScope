import json
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.permissions import get_current_user, require_roles, ROLE_ADMIN, ROLE_GIS_OFFICER, ROLE_PLANNER
from app.core.audit import log_audit
from app.models.user_models import User
from app.models.project_models import Project
from app.models.land_models import LandParcel, LandOwnerAsRecorded
from app.models.gis_route_models import EnvironmentalFeature, ProposedRoute
from app.schemas.parcel_gis_schema import GeoJSONImportRequest, GisImpactRequest
from app.gis.spatial_engine import (
    compute_area_sqm_and_centroid,
    create_corridor_buffer_geojson,
    calculate_polygon_intersection_sqm,
)

router = APIRouter(prefix="/gis", tags=["GIS Layers & Spatial Analysis"])


@router.get("/layers")
def get_gis_layers(
    project_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    parcels = db.query(LandParcel).filter(LandParcel.project_id == project_id).all()
    env_features = db.query(EnvironmentalFeature).filter(EnvironmentalFeature.project_id == project_id).all()
    routes = db.query(ProposedRoute).filter(ProposedRoute.project_id == project_id).all()

    parcel_features = []
    for p in parcels:
        owners = [o.recorded_name for o in p.recorded_owners]
        parcel_features.append({
            "type": "Feature",
            "id": p.id,
            "properties": {
                "id": p.id,
                "parcel_code": p.parcel_code,
                "survey_number": p.survey_number,
                "subdivision_number": p.subdivision_number,
                "village": p.village,
                "taluk": p.taluk,
                "district": p.district,
                "land_classification": p.land_classification,
                "land_extent_acres": p.land_extent_acres,
                "land_extent_sqm": p.land_extent_sqm,
                "document_status": p.document_status,
                "risk_category": p.risk_category,
                "recorded_owners": owners,
                "project_name": project.name,
                "is_demo_data": p.is_demo_data,
            },
            "geometry": json.loads(p.geometry_geojson),
        })

    env_geojson_features = [
        {
            "type": "Feature",
            "id": ef.id,
            "properties": {
                "id": ef.id,
                "feature_name": ef.feature_name,
                "feature_category": ef.feature_category,
                "severity": ef.severity,
                "source_dataset": ef.source_dataset,
                "required_review": ef.required_review,
            },
            "geometry": json.loads(ef.geometry_geojson),
        }
        for ef in env_features
    ]

    route_features = [
        {
            "type": "Feature",
            "id": r.id,
            "properties": {
                "id": r.id,
                "route_name": r.route_name,
                "distance_km": r.distance_km,
                "corridor_width_m": r.corridor_width_m,
                "routing_source": r.routing_source,
            },
            "geometry": json.loads(r.route_geojson),
        }
        for r in routes
    ]

    loc = project.locations[0] if project.locations else None
    return {
        "project_id": project.id,
        "project_name": project.name,
        "location": {
            "start_name": loc.start_location_name if loc else "",
            "dest_name": loc.destination_location_name if loc else "",
            "start_lat": loc.start_lat if loc else 13.0827,
            "start_lng": loc.start_lng if loc else 80.2707,
            "dest_lat": loc.dest_lat if loc else 13.3665,
            "dest_lng": loc.dest_lng if loc else 80.1456,
        },
        "layers": {
            "cadastral_parcels": {"type": "FeatureCollection", "features": parcel_features},
            "environmental_zones": {"type": "FeatureCollection", "features": env_geojson_features},
            "proposed_routes": {"type": "FeatureCollection", "features": route_features},
        },
        "disclaimer": "Fictional demonstration GeoJSON boundaries are explicitly marked DEMO DATA and do not represent official government survey maps.",
    }


@router.get("/parcels")
def get_gis_parcels_geojson(
    project_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    data = get_gis_layers(project_id=project_id, db=db)
    return data["layers"]["cadastral_parcels"]


@router.post("/import-geojson")
def import_geojson_parcels(
    payload: GeoJSONImportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_GIS_OFFICER])),
):
    features = payload.feature_collection.get("features", [])
    if not features:
        raise HTTPException(status_code=400, detail="GeoJSON FeatureCollection contains no features.")

    imported_count = 0
    for feat in features:
        geom = feat.get("geometry")
        if not geom or geom.get("type") not in ("Polygon", "MultiPolygon"):
            continue
        props = feat.get("properties") or {}
        geom_str = json.dumps(geom)
        area_sqm, c_lat, c_lng = compute_area_sqm_and_centroid(geom_str)
        acres = round(area_sqm / 4046.85642, 3)

        parcel = LandParcel(
            parcel_code=props.get("parcel_code") or f"GIS-{uuid.uuid4().hex[:6].upper()}",
            project_id=payload.project_id,
            survey_number=str(props.get("survey_number") or f"S-{imported_count + 1}"),
            subdivision_number=str(props.get("subdivision_number") or "1"),
            village=props.get("village") or payload.village,
            taluk=props.get("taluk") or payload.taluk,
            district=props.get("district") or payload.district,
            land_classification=props.get("land_classification") or payload.land_classification,
            land_extent_acres=acres,
            land_extent_sqm=area_sqm,
            document_status="Awaiting Verification",
            risk_category=props.get("risk_category") or "MEDIUM",
            geometry_geojson=geom_str,
            centroid_lat=c_lat,
            centroid_lng=c_lng,
            is_demo_data=True,
        )
        db.add(parcel)
        db.flush()
        db.add(
            LandOwnerAsRecorded(
                parcel_id=parcel.id,
                recorded_name=props.get("recorded_owner") or "Imported GIS Demo Record",
                source_record_type="Imported GeoJSON",
                is_demo_data=True,
            )
        )
        imported_count += 1

    db.commit()
    log_audit(db, current_user.id, "GEOJSON_IMPORTED", "land_parcels", payload.project_id, {"count": imported_count})
    return {"message": f"Imported {imported_count} GeoJSON parcel polygons.", "imported_count": imported_count}


@router.post("/impact-analysis")
def run_gis_impact_analysis(
    payload: GisImpactRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles([ROLE_ADMIN, ROLE_GIS_OFFICER, ROLE_PLANNER])),
):
    corridor_str = json.dumps(payload.corridor_geojson)
    geom_type = payload.corridor_geojson.get("type")
    if geom_type == "LineString":
        buffer_str = create_corridor_buffer_geojson(corridor_str, payload.corridor_width_m)
    else:
        buffer_str = corridor_str

    parcels = db.query(LandParcel).filter(LandParcel.project_id == payload.project_id).all()
    affected = []
    total_area_sqm = 0.0
    for p in parcels:
        inter_sqm = calculate_polygon_intersection_sqm(buffer_str, p.geometry_geojson)
        if inter_sqm > 0:
            total_area_sqm += inter_sqm
            affected.append({
                "parcel_id": p.id,
                "parcel_code": p.parcel_code,
                "survey_number": p.survey_number,
                "village": p.village,
                "land_classification": p.land_classification,
                "intersection_area_sqm": inter_sqm,
                "risk_category": p.risk_category,
            })

    return {
        "corridor_buffer_geojson": json.loads(buffer_str),
        "affected_parcel_count": len(affected),
        "total_affected_area_sqm": round(total_area_sqm, 2),
        "total_affected_area_ha": round(total_area_sqm / 10000.0, 4),
        "affected_parcels": affected,
    }