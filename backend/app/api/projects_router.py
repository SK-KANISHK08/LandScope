import json
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.permissions import get_current_user, require_roles, ROLE_ADMIN, ROLE_PLANNER
from app.core.audit import log_audit
from app.models.user_models import User, Department
from app.models.project_models import Project, ProjectLocation
from app.models.review_report_models import DepartmentReview
from app.schemas.project_schema import ProjectCreate, ProjectUpdate, ProjectOut, ProjectLocationOut

router = APIRouter(prefix="/projects", tags=["Projects"])

def _serialize_project(p: Project) -> ProjectOut:
    loc = p.locations[0] if p.locations else None
    loc_out = ProjectLocationOut.model_validate(loc) if loc else None
    try:
        assigned = json.loads(p.assigned_user_ids or "[]")
    except Exception:
        assigned = []
    return ProjectOut(
        id=p.id,
        project_code=p.project_code,
        name=p.name,
        category=p.category,
        description=p.description,
        responsible_department=p.responsible_department,
        infrastructure_type=p.infrastructure_type,
        corridor_width_m=p.corridor_width_m,
        estimated_length_km=p.estimated_length_km,
        required_land_area_ha=p.required_land_area_ha,
        priority=p.priority,
        estimated_budget_cr=p.estimated_budget_cr,
        start_date=p.start_date,
        expected_completion_date=p.expected_completion_date,
        status=p.status,
        is_demo_data=p.is_demo_data,
        assigned_user_ids=assigned,
        location=loc_out,
    )

@router.get("", response_model=List[ProjectOut])
def list_projects(
    search: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = db.query(Project)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (Project.name.ilike(term))
            | (Project.project_code.ilike(term))
            | (Project.responsible_department.ilike(term))
        )
    if category:
        query = query.filter(Project.category == category)
    if status_filter:
        query = query.filter(Project.status == status_filter)
    projects = query.order_by(Project.created_at.desc()).all()
    return [_serialize_project(p) for p in projects]

@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_PLANNER])),
):
    code = payload.project_code or f"PRJ-{uuid.uuid4().hex[:6].upper()}"
    if db.query(Project).filter(Project.project_code == code).first():
        raise HTTPException(status_code=400, detail="Project code already exists")

    project = Project(
        project_code=code,
        name=payload.name,
        category=payload.category,
        description=payload.description,
        responsible_department=payload.responsible_department,
        infrastructure_type=payload.infrastructure_type,
        corridor_width_m=payload.corridor_width_m,
        estimated_length_km=payload.estimated_length_km,
        required_land_area_ha=payload.required_land_area_ha,
        priority=payload.priority,
        estimated_budget_cr=payload.estimated_budget_cr,
        start_date=payload.start_date,
        expected_completion_date=payload.expected_completion_date,
        status=payload.status,
        assigned_user_ids=json.dumps(payload.assigned_user_ids),
        created_by=current_user.id,
    )
    db.add(project)
    db.flush()

    loc = ProjectLocation(
        project_id=project.id,
        start_location_name=payload.location.start_location_name,
        destination_location_name=payload.location.destination_location_name,
        start_lat=payload.location.start_lat,
        start_lng=payload.location.start_lng,
        dest_lat=payload.location.dest_lat,
        dest_lng=payload.location.dest_lng,
        resolved_start_display=payload.location.resolved_start_display or payload.location.start_location_name,
        resolved_dest_display=payload.location.resolved_dest_display or payload.location.destination_location_name,
    )
    db.add(loc)

    # Auto-initialize core department review workflows relevant to infrastructure acquisition
    core_codes = ["REV", "SLR", "PWD", "HWY", "ENV", "WRD", "FIN"]
    depts = db.query(Department).filter(Department.code.in_(core_codes)).all()
    for dept in depts:
        db.add(DepartmentReview(project_id=project.id, department_id=dept.id, review_status="Not Started"))

    db.commit()
    db.refresh(project)
    log_audit(db, current_user.id, "PROJECT_CREATED", "projects", project.id, {"code": code, "name": project.name})
    return _serialize_project(project)

@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return _serialize_project(project)

@router.put("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_PLANNER])),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    update_data = payload.model_dump(exclude_unset=True, exclude={"location", "assigned_user_ids"})
    for k, v in update_data.items():
        setattr(project, k, v)

    if payload.assigned_user_ids is not None:
        project.assigned_user_ids = json.dumps(payload.assigned_user_ids)

    if payload.location:
        loc = project.locations[0] if project.locations else ProjectLocation(project_id=project.id)
        for k, v in payload.location.model_dump().items():
            setattr(loc, k, v)
        if not project.locations:
            db.add(loc)

    db.commit()
    db.refresh(project)
    log_audit(db, current_user.id, "PROJECT_UPDATED", "projects", project.id)
    return _serialize_project(project)

@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_PLANNER])),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    code = project.project_code
    db.delete(project)
    db.commit()
    log_audit(db, current_user.id, "PROJECT_DELETED", "projects", project_id, {"code": code})
    return None