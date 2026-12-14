from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.permissions import get_current_user
from app.core.audit import log_audit
from app.models.user_models import User
from app.ai.recommendation_engine import generate_project_recommendation

router = APIRouter(prefix="/recommendations", tags=["Decision Recommendations"])


@router.post("/generate/{project_id}")
def generate_recommendation(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        res = generate_project_recommendation(db, project_id)
        log_audit(db, current_user.id, "RECOMMENDATION_GENERATED", "recommendations", project_id)
        return res
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))


@router.get("/project/{project_id}")
def get_project_recommendation(
    project_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    try:
        return generate_project_recommendation(db, project_id)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))