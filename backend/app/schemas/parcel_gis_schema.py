from typing import Optional, List, Dict, Any
from pydantic import BaseModel


class OwnerOut(BaseModel):
    id: int
    recorded_name: str
    relationship_detail: Optional[str]
    share_percentage: float
    source_record_type: Optional[str]

    class Config:
        from_attributes = True


class ParcelOut(BaseModel):
    id: int
    parcel_code: str
    project_id: int
    survey_number: str
    subdivision_number: Optional[str]
    village: str
    taluk: str
    district: str
    land_classification: str
    land_extent_acres: float
    land_extent_sqm: float
    guidance_value_per_acre_inr: float
    document_status: str
    risk_category: str
    centroid_lat: Optional[float]
    centroid_lng: Optional[float]
    geometry_geojson: Dict[str, Any]
    is_demo_data: bool
    recorded_owners: List[OwnerOut] = []


class GeoJSONImportRequest(BaseModel):
    project_id: int
    village: str = "Imported Village (DEMO)"
    taluk: str = "Imported Taluk"
    district: str = "Tiruvallur"
    land_classification: str = "Agricultural"
    feature_collection: Dict[str, Any]


class GisImpactRequest(BaseModel):
    project_id: int
    corridor_geojson: Dict[str, Any]
    corridor_width_m: float = 45.0