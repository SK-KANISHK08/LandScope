import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.permissions import get_current_user, require_roles, ROLE_ADMIN, ROLE_PLANNER, ROLE_REVIEWER
from app.core.audit import log_audit
from app.models.user_models import User, Department, Notification
from app.models.review_report_models import DepartmentReview, DepartmentComment
from app.schemas.review_report_schema import (
    DepartmentReviewCreate, DepartmentReviewUpdate, DepartmentCommentCreate
)

router = APIRouter(prefix="/departments", tags=["15-Department Review Workflow"])


def _serialize_review(rev: DepartmentReview) -> dict:
    dept = rev.department
    return {
        "id": rev.id,
        "project_id": rev.project_id,
        "department_id": rev.department_id,
        "department_code": dept.code if dept else "",
        "department_name": dept.name if dept else "",
        "department_purpose": dept.purpose if dept else "",
        "checklist_template": json.loads(dept.checklist_template) if dept and dept.checklist_template else [],
        "required_documents": json.loads(dept.required_documents) if dept and dept.required_documents else [],
        "checklist_progress": json.loads(rev.checklist_progress) if rev.checklist_progress else {},
        "review_status": rev.review_status,
        "risk_observations": rev.risk_observations,
        "recommendations": rev.recommendations,
        "updated_at": str(rev.updated_at),
        "comments": [
            {
                "id": c.id,
                "author_name": c.author.full_name if c.author else "Officer",
                "comment_type": c.comment_type,
                "comment_text": c.comment_text,
                "created_at": str(c.created_at),
            }
            for c in rev.comments
        ],
    }


@router.get("")
def list_all_departments(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    depts = db.query(Department).order_by(Department.id.asc()).all()
    return [
        {
            "id": d.id,
            "code": d.code,
            "name": d.name,
            "purpose": d.purpose,
            "checklist_template": json.loads(d.checklist_template or "[]"),
            "required_documents": json.loads(d.required_documents or "[]"),
        }
        for d in depts
    ]


@router.get("/project/{project_id}/reviews")
def list_project_reviews(
    project_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    reviews = db.query(DepartmentReview).filter(DepartmentReview.project_id == project_id).all()
    return [_serialize_review(r) for r in reviews]


@router.post("/reviews", status_code=status.HTTP_201_CREATED)
def assign_department_review(
    payload: DepartmentReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_PLANNER])),
):
    existing = (
        db.query(DepartmentReview)
        .filter(
            DepartmentReview.project_id == payload.project_id,
            DepartmentReview.department_id == payload.department_id,
        )
        .first()
    )
    if existing:
        return _serialize_review(existing)

    rev = DepartmentReview(
        project_id=payload.project_id,
        department_id=payload.department_id,
        review_status="Not Started",
    )
    db.add(rev)
    db.commit()
    db.refresh(rev)
    log_audit(db, current_user.id, "DEPARTMENT_ASSIGNED", "department_reviews", rev.id)
    return _serialize_review(rev)


@router.get("/reviews/{review_id}")
def get_review(
    review_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    rev = db.query(DepartmentReview).filter(DepartmentReview.id == review_id).first()
    if not rev:
        raise HTTPException(status_code=404, detail="Department review not found")
    return _serialize_review(rev)


@router.put("/reviews/{review_id}")
def update_review(
    review_id: int,
    payload: DepartmentReviewUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_REVIEWER, ROLE_PLANNER])),
):
    rev = db.query(DepartmentReview).filter(DepartmentReview.id == review_id).first()
    if not rev:
        raise HTTPException(status_code=404, detail="Department review not found")

    rev.review_status = payload.review_status
    rev.reviewer_id = current_user.id
    if payload.checklist_progress is not None:
        rev.checklist_progress = json.dumps(payload.checklist_progress)
    if payload.risk_observations is not None:
        rev.risk_observations = payload.risk_observations
    if payload.recommendations is not None:
        rev.recommendations = payload.recommendations

    if payload.review_status == "Clarification Required":
        db.add(
            Notification(
                project_id=rev.project_id,
                title=f"Clarification Requested — {rev.department.name if rev.department else 'Department'}",
                message=payload.risk_observations or "Additional survey/revenue clarification requested.",
                severity="warning",
            )
        )

    db.commit()
    db.refresh(rev)
    log_audit(db, current_user.id, "DEPARTMENT_REVIEW_UPDATED", "department_reviews", rev.id, {"status": rev.review_status})
    return _serialize_review(rev)


@router.post("/reviews/{review_id}/comments", status_code=status.HTTP_201_CREATED)
def add_review_comment(
    review_id: int,
    payload: DepartmentCommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rev = db.query(DepartmentReview).filter(DepartmentReview.id == review_id).first()
    if not rev:
        raise HTTPException(status_code=404, detail="Department review not found")

    comment = DepartmentComment(
        review_id=rev.id,
        user_id=current_user.id,
        comment_type=payload.comment_type,
        comment_text=payload.comment_text,
    )
    db.add(comment)
    db.commit()
    db.refresh(rev)
    return _serialize_review(rev)