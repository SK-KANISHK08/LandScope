import json
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sqlalchemy.orm import Session

from app.models.project_models import Project
from app.models.land_models import LandParcel
from app.models.document_models import LandDocument, DocumentInconsistency
from app.models.gis_route_models import EnvironmentalFeature, RouteScenario
from app.models.review_report_models import DepartmentReview
from app.models.assessment_models import RiskAssessment, RiskFactor


def _run_synthetic_ml_reference(features: List[float]) -> Dict[str, Any]:
    """
    Trains a small RandomForestClassifier on explicitly labelled SYNTHETIC training vectors
    for ML methodology demonstration alongside the deterministic rule-based engine.
    Reports accuracy ONLY on the synthetic benchmark set itself.
    """
    # Features: [missing_docs, mismatches, unverified_docs, env_overlaps, dept_clarifications, incomplete_fields]
    X_synth = np.array([
        [0, 0, 0, 0, 0, 0],  # LOW
        [0, 0, 1, 0, 0, 0],  # LOW
        [1, 0, 1, 0, 0, 0],  # MEDIUM
        [0, 1, 1, 1, 0, 0],  # MEDIUM
        [1, 1, 2, 1, 1, 0],  # HIGH
        [2, 2, 3, 2, 1, 1],  # HIGH
        [0, 2, 2, 1, 1, 0],  # HIGH
        [1, 0, 0, 1, 0, 1],  # MEDIUM
        [0, 0, 0, 1, 0, 0],  # LOW
        [2, 1, 2, 2, 2, 1],  # HIGH
        [1, 1, 1, 0, 1, 0],  # MEDIUM
        [0, 0, 1, 0, 0, 1],  # LOW
    ], dtype=float)
    y_synth = np.array([0, 0, 1, 1, 2, 2, 2, 1, 0, 2, 1, 0])  # 0=LOW, 1=MEDIUM, 2=HIGH

    clf = RandomForestClassifier(n_estimators=40, random_state=42)
    clf.fit(X_synth, y_synth)
    synth_acc = round(float(accuracy_score(y_synth, clf.predict(X_synth))) * 100.0, 1)

    pred_idx = int(clf.predict(np.array([features], dtype=float))[0])
    probs = clf.predict_proba(np.array([features], dtype=float))[0]
    labels = ["LOW", "MEDIUM", "HIGH"]

    return {
        "ml_predicted_category": labels[pred_idx],
        "class_probabilities": {
            "LOW": round(float(probs[0]), 3),
            "MEDIUM": round(float(probs[1]), 3),
            "HIGH": round(float(probs[2]), 3),
        },
        "training_data_source": "SYNTHETIC REFERENCE DATASET (12 labelled feature vectors — non-historical)",
        "evaluated_synthetic_accuracy_pct": synth_acc,
        "validation_caveat": "Evaluated solely on synthetic demonstration vectors; does not represent real-world external accuracy.",
    }


def evaluate_project_risk(
    db: Session, project_id: int, scenario_id: Optional[int] = None
) -> Dict[str, Any]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise ValueError("Project not found")

    parcels = db.query(LandParcel).filter(LandParcel.project_id == project_id).all()
    documents = db.query(LandDocument).filter(LandDocument.project_id == project_id).all()
    inconsistencies = (
        db.query(DocumentInconsistency)
        .filter(DocumentInconsistency.project_id == project_id, DocumentInconsistency.is_resolved == False)  # noqa: E712
        .all()
    )
    env_features = db.query(EnvironmentalFeature).filter(EnvironmentalFeature.project_id == project_id).all()
    reviews = db.query(DepartmentReview).filter(DepartmentReview.project_id == project_id).all()

    factors: List[Dict[str, Any]] = []
    verification_steps: List[str] = []
    total_points = 0.0

    # 1. Missing documents per parcel
    doc_parcel_ids = {d.parcel_id for d in documents if d.parcel_id}
    parcels_without_docs = [p for p in parcels if p.id not in doc_parcel_ids]
    if parcels_without_docs:
        pts = min(len(parcels_without_docs) * 6.0, 20.0)
        total_points += pts
        factors.append({
            "parcel_id": parcels_without_docs[0].id,
            "factor_name": "Missing Revenue Documents",
            "weight_contribution": pts,
            "severity": "HIGH" if len(parcels_without_docs) >= 2 else "MEDIUM",
            "evidence_detail": f"{len(parcels_without_docs)} parcel(s) lack linked Patta/Chitta/Adangal records ({', '.join(p.parcel_code for p in parcels_without_docs[:4])}).",
        })
        verification_steps.append("Obtain certified Patta, Chitta, and Adangal extracts from Taluk office for unlinked parcels.")

    # 2. Specific document inconsistencies (survey mismatch, owner conflict, extent discrepancy)
    for inc in inconsistencies:
        pts = 12.0 if inc.severity == "HIGH" else 7.0
        total_points += pts
        factors.append({
            "parcel_id": None,
            "factor_name": inc.issue_type,
            "weight_contribution": pts,
            "severity": inc.severity,
            "evidence_detail": inc.description,
        })
        verification_steps.append(f"Resolve '{inc.issue_type}' via physical FMB sketch inspection and Sub-Registrar encumbrance verification.")

    # 3. Unresolved document verifications & ownership claims requiring review
    unverified_docs = [d for d in documents if d.verification_status != "Verified"]
    if unverified_docs:
        pts = min(len(unverified_docs) * 5.0, 15.0)
        total_points += pts
        factors.append({
            "parcel_id": unverified_docs[0].parcel_id,
            "factor_name": "Unresolved Document Verifications",
            "weight_contribution": pts,
            "severity": "MEDIUM",
            "evidence_detail": f"{len(unverified_docs)} uploaded document(s) remain unverified by a Land Records Officer.",
        })
        verification_steps.append("Complete Land Records Officer sign-off for all pending revenue records.")

    # 4. Environmental restrictions
    if env_features:
        pts = min(len(env_features) * 10.0, 22.0)
        total_points += pts
        factors.append({
            "parcel_id": None,
            "factor_name": "Environmental & Hydrological Restriction Zones",
            "weight_contribution": pts,
            "severity": "HIGH",
            "evidence_detail": f"{len(env_features)} ecological/water feature(s) present in project corridor ({', '.join(e.feature_name for e in env_features[:3])}).",
        })
        verification_steps.append("Conduct joint site inspection with Water Resources and Environment & Forest Departments.")

    # 5. Department observations & missing approvals
    clarifications = [r for r in reviews if r.review_status in ("Clarification Required", "Not Started")]
    if clarifications:
        pts = min(len(clarifications) * 2.5, 12.0)
        total_points += pts
        factors.append({
            "parcel_id": None,
            "factor_name": "Pending Inter-Departmental Reviews",
            "weight_contribution": pts,
            "severity": "MEDIUM",
            "evidence_detail": f"{len(clarifications)} relevant department review(s) are still pending or require clarification.",
        })
        verification_steps.append("Address pending departmental observations before finalizing corridor alignment.")

    # 6. Incomplete project metadata
    incomplete_fields = []
    if not project.description:
        incomplete_fields.append("description")
    if project.required_land_area_ha <= 0:
        incomplete_fields.append("required_land_area_ha")
    if project.estimated_budget_cr <= 0:
        incomplete_fields.append("estimated_budget_cr")
    if incomplete_fields:
        pts = 6.0
        total_points += pts
        factors.append({
            "parcel_id": None,
            "factor_name": "Incomplete Project Baseline Data",
            "weight_contribution": pts,
            "severity": "LOW",
            "evidence_detail": f"Missing or zero baseline fields: {', '.join(incomplete_fields)}.",
        })

    score = min(round(total_points, 1), 100.0)
    category = "HIGH" if score >= 60.0 else ("MEDIUM" if score >= 30.0 else "LOW")

    if not verification_steps:
        verification_steps.append("Maintain periodic field audit logs prior to statutory Section 11 preliminary notification.")

    # Run transparent synthetic ML reference
    ml_ref = _run_synthetic_ml_reference([
        float(len(parcels_without_docs)),
        float(len(inconsistencies)),
        float(len(unverified_docs)),
        float(len(env_features)),
        float(len(clarifications)),
        float(len(incomplete_fields)),
    ])

    explanation = (
        f"Rule-based pre-acquisition risk score is {score}/100 ({category}) based on "
        f"{len(factors)} detected evidence factor(s) across {len(parcels)} parcels and {len(documents)} documents. "
        f"This score is an analytical prioritization aid and does not constitute a legal clearance or title determination."
    )

    # Persist assessment to database
    db.query(RiskAssessment).filter(RiskAssessment.project_id == project_id).delete()
    assessment = RiskAssessment(
        project_id=project_id,
        scenario_id=scenario_id,
        overall_risk_score=score,
        risk_category=category,
        explanation=explanation,
        suggested_verification_steps=json.dumps(list(dict.fromkeys(verification_steps))),
    )
    db.add(assessment)
    db.flush()

    for f in factors:
        db.add(
            RiskFactor(
                assessment_id=assessment.id,
                parcel_id=f["parcel_id"],
                factor_name=f["factor_name"],
                weight_contribution=f["weight_contribution"],
                severity=f["severity"],
                evidence_detail=f["evidence_detail"],
            )
        )

    db.commit()

    affected_parcels = [
        {
            "id": p.id,
            "parcel_code": p.parcel_code,
            "survey_number": p.survey_number,
            "village": p.village,
            "land_classification": p.land_classification,
            "document_status": p.document_status,
            "risk_category": p.risk_category,
        }
        for p in parcels
        if p.risk_category in ("HIGH", "MEDIUM") or p.id not in doc_parcel_ids
    ]

    return {
        "project_id": project_id,
        "overall_risk_score": score,
        "risk_category": category,
        "explanation": explanation,
        "factors": factors,
        "suggested_verification_steps": list(dict.fromkeys(verification_steps)),
        "affected_parcels": affected_parcels,
        "ml_reference": ml_ref,
    }