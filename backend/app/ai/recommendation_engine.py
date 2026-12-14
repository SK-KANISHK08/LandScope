import json
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.project_models import Project
from app.models.land_models import LandParcel
from app.models.document_models import LandDocument, DocumentInconsistency
from app.models.gis_route_models import RouteScenario, EnvironmentalFeature
from app.models.review_report_models import DepartmentReview, Recommendation
from app.ai.risk_engine import evaluate_project_risk
from app.gis.impact_calculator import compute_social_impact, compute_environmental_analysis


def _gemini_polish_summary(raw_summary: str, evidence: List[str]) -> str:
    if not settings.GEMINI_API_KEY:
        return raw_summary
    try:
        from google import genai
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        prompt = (
            "Rewrite the following pre-acquisition infrastructure decision-support summary in concise, formal "
            "government advisory prose. Use ONLY the provided facts—do not invent statistics or legal approvals. "
            "Return JSON with key 'executive_summary'.\n\n"
            f"DRAFT SUMMARY:\n{raw_summary}\n\nEVIDENCE:\n" + "\n".join(f"- {e}" for e in evidence)
        )
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )
        parsed = json.loads(resp.text)
        return parsed.get("executive_summary") or raw_summary
    except Exception:
        return raw_summary


def generate_project_recommendation(db: Session, project_id: int) -> Dict[str, Any]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise ValueError("Project not found")

    scenarios = (
        db.query(RouteScenario)
        .filter(RouteScenario.project_id == project_id)
        .order_by(RouteScenario.overall_score.desc())
        .all()
    )
    parcels = db.query(LandParcel).filter(LandParcel.project_id == project_id).all()
    docs = db.query(LandDocument).filter(LandDocument.project_id == project_id).all()
    unresolved_issues = (
        db.query(DocumentInconsistency)
        .filter(DocumentInconsistency.project_id == project_id, DocumentInconsistency.is_resolved == False)  # noqa: E712
        .all()
    )
    reviews = db.query(DepartmentReview).filter(DepartmentReview.project_id == project_id).all()
    risk_data = evaluate_project_risk(db, project_id)
    social_data = compute_social_impact(db, project_id)
    env_data = compute_environmental_analysis(db, project_id)

    evidence: List[str] = [
        f"Project '{project.name}' ({project.project_code}) spans {project.estimated_length_km} km with {project.corridor_width_m} m corridor width.",
        f"Parcel & Document Repository: {len(parcels)} parcels analysed, {len(docs)} documents uploaded, {len(unresolved_issues)} unresolved record inconsistencies.",
        f"Risk Assessment: Overall score {risk_data['overall_risk_score']}/100 ({risk_data['risk_category']} RISK).",
        f"Social Screening: {social_data['affected_residential_parcels']} residential parcels (~{social_data['estimated_affected_households']} indicative households) and {social_data['affected_agricultural_parcels']} agricultural parcels.",
        f"Environmental Overlay: {env_data['total_environmental_zones']} water/ecological feature(s) flagged in the corridor region.",
    ]

    advantages: List[str] = []
    disadvantages: List[str] = []
    unresolved_risks: List[str] = [f"[{i.severity}] {i.issue_type}: {i.description}" for i in unresolved_issues]
    missing_info: List[str] = []
    next_steps: List[str] = list(risk_data.get("suggested_verification_steps", []))

    top_scenario = scenarios[0] if scenarios else None
    runner_up = scenarios[1] if len(scenarios) > 1 else None

    if top_scenario:
        evidence.append(
            f"Top-Ranked Corridor: {top_scenario.scenario_code} ({top_scenario.scenario_title}) scored {top_scenario.overall_score}/100 "
            f"({top_scenario.route_length_km} km, {top_scenario.affected_parcel_count} affected parcels, ₹{top_scenario.estimated_acquisition_cost_cr} Cr indicative cost)."
        )
        advantages.append(
            f"{top_scenario.scenario_code} achieves the highest weighted suitability score ({top_scenario.overall_score}/100) among {len(scenarios)} evaluated alignment(s)."
        )
        if runner_up:
            diff_res = runner_up.residential_parcel_count - top_scenario.residential_parcel_count
            if diff_res > 0:
                advantages.append(
                    f"{top_scenario.scenario_code} affects {diff_res} fewer residential parcel(s) than {runner_up.scenario_code}."
                )
            elif diff_res < 0:
                disadvantages.append(
                    f"{top_scenario.scenario_code} affects {abs(diff_res)} more residential parcel(s) than {runner_up.scenario_code}."
                )
        if top_scenario.environmental_overlap_count > 0:
            disadvantages.append(
                f"{top_scenario.scenario_code} intersects {top_scenario.environmental_overlap_count} environmental/hydrological buffer zone(s)."
            )
        if top_scenario.document_risk_count > 0:
            disadvantages.append(
                f"{top_scenario.scenario_code} corridor includes {top_scenario.document_risk_count} parcel(s) with unverified or flagged revenue records."
            )
    else:
        missing_info.append("No alternative route scenarios (Scenario A/B/C) have been simulated yet in the Route Simulator.")
        next_steps.insert(0, "Simulate at least two road-network corridor alternatives in Route Simulator for comparative ranking.")

    unverified_docs = [d for d in docs if d.verification_status != "Verified"]
    if unverified_docs:
        missing_info.append(f"{len(unverified_docs)} uploaded land document(s) still require Land Records Officer verification.")

    pending_depts = [
        r.department.name for r in reviews
        if r.department and r.review_status in ("Not Started", "Clarification Required")
    ]
    if pending_depts:
        missing_info.append(f"Departmental observations pending from: {', '.join(pending_depts[:6])}.")
        next_steps.append("Collect pending inter-departmental observations and resolve clarification requests.")

    if env_data["total_environmental_zones"] > 0:
        unresolved_risks.append(
            f"Environmental verification required for {env_data['total_environmental_zones']} water/ecological feature(s) before any acquisition step."
        )

    if top_scenario and runner_up:
        draft_summary = (
            f"{top_scenario.scenario_code} ({top_scenario.scenario_title}) ranks ahead of {runner_up.scenario_code} "
            f"(Score {top_scenario.overall_score}/100 vs {runner_up.overall_score}/100) with {top_scenario.affected_parcel_count} "
            f"affected parcels and an indicative compensation estimate of ₹{top_scenario.estimated_acquisition_cost_cr} Cr. "
            f"However, field survey verification, resolution of {len(unresolved_issues)} record discrepancy(ies), and "
            f"departmental clearances remain mandatory before any land acquisition decision."
        )
    elif top_scenario:
        draft_summary = (
            f"{top_scenario.scenario_code} ({top_scenario.scenario_title}) has been evaluated with a suitability score of "
            f"{top_scenario.overall_score}/100 ({top_scenario.affected_parcel_count} affected parcels). "
            f"Additional route alternatives and pending revenue/environmental verifications are recommended prior to acquisition."
        )
    else:
        draft_summary = (
            f"Preliminary screening for '{project.name}' indicates a {risk_data['risk_category']} risk profile "
            f"({risk_data['overall_risk_score']}/100) across {len(parcels)} registered parcels. "
            f"Run alternative route simulations and complete pending document verifications before selecting a corridor."
        )

    final_summary = _gemini_polish_summary(draft_summary, evidence)

    # Persist recommendation
    db.query(Recommendation).filter(Recommendation.project_id == project_id).delete()
    rec = Recommendation(
        project_id=project_id,
        recommended_scenario_code=top_scenario.scenario_code if top_scenario else None,
        executive_summary=final_summary,
        supporting_evidence=json.dumps(evidence),
        advantages=json.dumps(advantages or ["Baseline GIS and revenue screening initialized."]),
        disadvantages=json.dumps(disadvantages or ["No major comparative alignment penalty identified yet."]),
        unresolved_risks=json.dumps(unresolved_risks or ["No critical unresolved risks recorded."]),
        missing_information=json.dumps(missing_info or ["Core baseline datasets present; field ground-truthing still required."]),
        suggested_next_steps=json.dumps(list(dict.fromkeys(next_steps))),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    return {
        "id": rec.id,
        "project_id": project_id,
        "recommended_scenario_code": rec.recommended_scenario_code,
        "executive_summary": rec.executive_summary,
        "supporting_evidence": json.loads(rec.supporting_evidence),
        "advantages": json.loads(rec.advantages),
        "disadvantages": json.loads(rec.disadvantages),
        "unresolved_risks": json.loads(rec.unresolved_risks),
        "missing_information": json.loads(rec.missing_information),
        "suggested_next_steps": json.loads(rec.suggested_next_steps),
        "disclaimer": "Decision-support synthesis only. Does not establish legal title, authorize acquisition, or grant statutory clearance.",
    }