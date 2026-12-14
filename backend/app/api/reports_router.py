import os
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.permissions import get_current_user, require_roles, ROLE_ADMIN, ROLE_PLANNER
from app.core.audit import log_audit
from app.models.user_models import User, Notification
from app.models.review_report_models import GeneratedReport
from app.schemas.review_report_schema import ReportGenerateRequest
from app.reports.pdf_generator import generate_pdf_report

router = APIRouter(tags=["Reports & Notifications"])


@router.post("/reports/generate", status_code=status.HTTP_201_CREATED)
def create_report(
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_PLANNER])),
):
    try:
        report_code, file_path = generate_pdf_report(db, payload.project_id, payload.report_type)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))

    rpt = GeneratedReport(
        report_code=report_code,
        project_id=payload.project_id,
        report_type=payload.report_type,
        file_path=file_path,
        generated_by=current_user.id,
    )
    db.add(rpt)
    db.commit()
    db.refresh(rpt)
    log_audit(db, current_user.id, "PDF_REPORT_GENERATED", "generated_reports", rpt.id, {"code": report_code})
    return {
        "id": rpt.id,
        "report_code": rpt.report_code,
        "project_id": rpt.project_id,
        "report_type": rpt.report_type,
        "created_at": str(rpt.created_at),
    }


@router.get("/reports")
def list_reports(
    project_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(GeneratedReport)
    if project_id:
        q = q.filter(GeneratedReport.project_id == project_id)
    rows = q.order_by(GeneratedReport.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "report_code": r.report_code,
            "project_id": r.project_id,
            "report_type": r.report_type,
            "created_at": str(r.created_at),
        }
        for r in rows
    ]


@router.get("/reports/{report_id}/download")
def download_report(
    report_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    rpt = db.query(GeneratedReport).filter(GeneratedReport.id == report_id).first()
    if not rpt or not os.path.exists(rpt.file_path):
        raise HTTPException(status_code=404, detail="Generated PDF file not found on server")
    return FileResponse(path=rpt.file_path, media_type="application/pdf", filename=f"{rpt.report_code}.pdf")


@router.get("/notifications")
def list_notifications(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    rows = db.query(Notification).order_by(Notification.created_at.desc()).limit(30).all()
    return [
        {
            "id": n.id,
            "project_id": n.project_id,
            "title": n.title,
            "message": n.message,
            "severity": n.severity,
            "is_read": n.is_read,
            "created_at": str(n.created_at),
        }
        for n in rows
    ]


@router.put("/notifications/{notif_id}/read")
def mark_notification_read(
    notif_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    n = db.query(Notification).filter(Notification.id == notif_id).first()
    if n:
        n.is_read = True
        db.commit()
    return {"status": "ok"}