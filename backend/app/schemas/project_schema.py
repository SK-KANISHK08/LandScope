from typing import Optional, List
from pydantic import BaseModel, Field

class ProjectLocationIn(BaseModel):
    start_location_name: str = Field(..., min_length=2)
    destination_location_name: str = Field(..., min_length=2)
    start_lat: float = Field(..., ge=-90, le=90)
    start_lng: float = Field(..., ge=-180, le=180)
    dest_lat: float = Field(..., ge=-90, le=90)
    dest_lng: float = Field(..., ge=-180, le=180)
    resolved_start_display: Optional[str] = None
    resolved_dest_display: Optional[str] = None

class ProjectCreate(BaseModel):
    project_code: Optional[str] = None
    name: str = Field(..., min_length=3, max_length=200)
    category: str
    description: Optional[str] = ""
    responsible_department: str
    infrastructure_type: str
    corridor_width_m: float = Field(45.0, gt=0)
    estimated_length_km: float = Field(0.0, ge=0)
    required_land_area_ha: float = Field(0.0, ge=0)
    priority: str = "High"
    estimated_budget_cr: float = Field(0.0, ge=0)
    start_date: Optional[str] = None
    expected_completion_date: Optional[str] = None
    status: str = "Under Analysis"
    assigned_user_ids: List[int] = []
    location: ProjectLocationIn

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    responsible_department: Optional[str] = None
    infrastructure_type: Optional[str] = None
    corridor_width_m: Optional[float] = None
    estimated_length_km: Optional[float] = None
    required_land_area_ha: Optional[float] = None
    priority: Optional[str] = None
    estimated_budget_cr: Optional[float] = None
    start_date: Optional[str] = None
    expected_completion_date: Optional[str] = None
    status: Optional[str] = None
    assigned_user_ids: Optional[List[int]] = None
    location: Optional[ProjectLocationIn] = None

class ProjectLocationOut(ProjectLocationIn):
    id: int
    class Config:
        from_attributes = True

class ProjectOut(BaseModel):
    id: int
    project_code: str
    name: str
    category: str
    description: Optional[str]
    responsible_department: str
    infrastructure_type: str
    corridor_width_m: float
    estimated_length_km: float
    required_land_area_ha: float
    priority: str
    estimated_budget_cr: float
    start_date: Optional[str]
    expected_completion_date: Optional[str]
    status: str
    is_demo_data: bool
    assigned_user_ids: List[int] = []
    location: Optional[ProjectLocationOut] = None

    class Config:
        from_attributes = True