import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.permissions import get_current_user
from app.models.user_models import User
from app.models.land_models import LandParcel
from app.schemas.parcel_gis_schema import ParcelOut, OwnerOut
from app.ai.relationship_graph import build_project_relationship_graph

router = APIRouter(prefix="/parcels", tags=["Land Parcels & Relationship Intelligence"])


def serialize_parcel(p: LandParcel) -> ParcelOut:
    return ParcelOut(
        id=p.id,
        parcel_code=p.parcel_code,
        project_id=p.project_id,
        survey_number=p.survey_number,
        subdivision_number=p.subdivision_number,
        village=p.village,
        taluk=p.taluk,
        district=p.district,
        land_classification=p.land_classification,
        land_extent_acres=p.land_extent_acres,
        land_extent_sqm=p.land_extent_sqm,
        guidance_value_per_acre_inr=p.guidance_value_per_acre_inr,
        document_status=p.document_status,
        risk_category=p.risk_category,
        centroid_lat=p.centroid_lat,
        centroid_lng=p.centroid_lng,
        geometry_geojson=json.loads(p.geometry_geojson),
        is_demo_data=p.is_demo_data,
        recorded_owners=[OwnerOut.model_validate(o) for o in p.recorded_owners],
    )


@router.get("", response_model=List[ParcelOut])
def list_parcels(
    project_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(LandParcel)
    if project_id:
        q = q.filter(LandParcel.project_id == project_id)
    return [serialize_parcel(p) for p in q.all()]


@router.get("/search", response_model=List[ParcelOut])
def search_parcels(
    q: str = Query(..., min_length=1),
    project_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    term = f"%{q.strip()}%"
    query = db.query(LandParcel).filter(
        (LandParcel.parcel_code.ilike(term))
        | (LandParcel.survey_number.ilike(term))
        | (LandParcel.village.ilike(term))
    )
    if project_id:
        query = query.filter(LandParcel.project_id == project_id)
    return [serialize_parcel(p) for p in query.all()]


@router.get("/project/{project_id}/graph")
def get_project_relationship_graph(
    project_id: int,
    parcel_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return build_project_relationship_graph(db, project_id=project_id, focus_parcel_id=parcel_id)


@router.get("/{parcel_id}", response_model=ParcelOut)
def get_parcel(
    parcel_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    p = db.query(LandParcel).filter(LandParcel.id == parcel_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Parcel not found")
    return serialize_parcel(p)


@router.get("/{parcel_id}/relationships")
def get_parcel_relationships(
    parcel_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    p = db.query(LandParcel).filter(LandParcel.id == parcel_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Parcel not found")
    return build_project_relationship_graph(db, project_id=p.project_id, focus_parcel_id=p.id)