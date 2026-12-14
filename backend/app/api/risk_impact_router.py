from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.permissions import get_current_user
from app.core.audit import log_audit
from app.models.user_models import User
from app.schemas.risk_impact_schema import RiskAnalyseRequest
from app.ai.risk_engine import evaluate_project_risk
from app.gis.impact_calculator import compute_social_impact, compute_environmental_analysis

router = APIRouter(prefix="/risk", tags=["Risk, Social & Environmental Impact"])


@router.post("/analyse")
def run_risk_analysis(
    payload: RiskAnalyseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        result = evaluate_project_risk(db, payload.project_id, payload.scenario_id)
        log_audit(db, current_user.id, "RISK_ANALYSED", "risk_assessments", payload.project_id, {"score": result["overall_risk_score"]})
        return result
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))


@router.get("/project/{project_id}")
def get_project_risk(
    project_id: int,
    scenario_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    try:
        return evaluate_project_risk(db, project_id, scenario_id)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))


@router.get("/social-impact/{project_id}")
def get_social_impact(
    project_id: int,
    scenario_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return compute_social_impact(db, project_id, scenario_id)


@router.get("/environmental/{project_id}")
def get_environmental_impact(
    project_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return compute_environmental_analysis(db, project_id)