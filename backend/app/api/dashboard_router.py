from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import get_db
from app.core.permissions import get_current_user
from app.models.user_models import User, Notification, AuditLog
from app.models.project_models import Project
from app.models.land_models import LandParcel
from app.models.document_models import LandDocument
from app.models.gis_route_models import EnvironmentalFeature
from app.models.review_report_models import DepartmentReview

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("/summary")
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    total_projects = db.query(Project).count()
    under_analysis = db.query(Project).filter(Project.status == "Under Analysis").count()
    total_parcels = db.query(LandParcel).count()
    docs_uploaded = db.query(LandDocument).count()
    docs_awaiting = db.query(LandDocument).filter(
        LandDocument.verification_status.in_(["Awaiting Verification", "Discrepancy Flagged"])
    ).count()

    high_risk = db.query(LandParcel).filter(LandParcel.risk_category == "HIGH").count()
    medium_risk = db.query(LandParcel).filter(LandParcel.risk_category == "MEDIUM").count()
    low_risk = db.query(LandParcel).filter(LandParcel.risk_category == "LOW").count()

    affected_area_ha = db.query(func.coalesce(func.sum(Project.required_land_area_ha), 0.0)).scalar()
    pending_reviews = db.query(DepartmentReview).filter(
        DepartmentReview.review_status.in_(["Not Started", "Under Review", "Clarification Required"])
    ).count()
    env_alerts = db.query(EnvironmentalFeature).count()

    return {
        "kpis": {
            "total_projects": total_projects,
            "projects_under_analysis": under_analysis,
            "total_parcels_analysed": total_parcels,
            "documents_uploaded": docs_uploaded,
            "documents_awaiting_verification": docs_awaiting,
            "high_risk_parcels": high_risk,
            "medium_risk_parcels": medium_risk,
            "low_risk_parcels": low_risk,
            "estimated_affected_land_area_ha": round(float(affected_area_ha or 0.0), 2),
            "pending_department_reviews": pending_reviews,
            "environmental_alerts": env_alerts,
        },
        "data_note": "Metrics computed directly from persistent database records (includes clearly labelled DEMO DATA where seeded).",
    }

@router.get("/analytics")
def get_dashboard_analytics(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    # 1. Project status distribution
    status_rows = (
        db.query(Project.status, func.count(Project.id))
        .group_by(Project.status)
        .all()
    )
    project_status_chart = [{"name": s or "Unspecified", "count": c} for s, c in status_rows]

    # 2. Risk distribution
    risk_rows = (
        db.query(LandParcel.risk_category, func.count(LandParcel.id))
        .group_by(LandParcel.risk_category)
        .all()
    )
    risk_distribution_chart = [{"name": r, "count": c} for r, c in risk_rows]

    # 3. Document verification status
    doc_rows = (
        db.query(LandDocument.verification_status, func.count(LandDocument.id))
        .group_by(LandDocument.verification_status)
        .all()
    )
    document_verification_chart = [{"name": d, "count": c} for d, c in doc_rows]

    # 4. Project impact comparison
    projects = db.query(Project).all()
    project_impact_chart = []
    for p in projects:
        parcel_count = db.query(LandParcel).filter(LandParcel.project_id == p.id).count()
        high_risk_count = (
            db.query(LandParcel)
            .filter(LandParcel.project_id == p.id, LandParcel.risk_category == "HIGH")
            .count()
        )
        project_impact_chart.append(
            {
                "project": p.project_code,
                "name": p.name,
                "required_area_ha": p.required_land_area_ha,
                "parcels": parcel_count,
                "high_risk_parcels": high_risk_count,
            }
        )

    # 5. Recent activity & notifications
    recent_logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(8).all()
    recent_activity = [
        {
            "id": log.id,
            "action": log.action,
            "entity_type": log.entity_type,
            "details": log.details,
            "created_at": str(log.created_at),
        }
        for log in recent_logs
    ]

    notifs = db.query(Notification).order_by(Notification.created_at.desc()).limit(6).all()
    notifications = [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "severity": n.severity,
            "is_read": n.is_read,
            "created_at": str(n.created_at),
        }
        for n in notifs
    ]

    pending_docs = (
        db.query(LandDocument)
        .filter(LandDocument.verification_status != "Verified")
        .limit(5)
        .all()
    )
    pending_actions = [
        {
            "type": "Document Verification",
            "title": f"{d.document_category}: {d.file_name}",
            "status": d.verification_status,
        }
        for d in pending_docs
    ]

    return {
        "project_status_chart": project_status_chart,
        "risk_distribution_chart": risk_distribution_chart,
        "document_verification_chart": document_verification_chart,
        "project_impact_chart": project_impact_chart,
        "recent_activity": recent_activity,
        "notifications": notifications,
        "pending_actions": pending_actions,
    }