import json
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.permissions import get_current_user, require_roles, ROLE_ADMIN, ROLE_PLANNER
from app.core.audit import log_audit
from app.models.user_models import User
from app.models.land_models import LandParcel
from app.models.gis_route_models import ProposedRoute, RouteScenario, AffectedParcel, EnvironmentalFeature
from app.schemas.route_sim_schema import ScenarioCreateRequest, ScenarioCompareRequest, DecisionWeights
from app.gis.spatial_engine import create_corridor_buffer_geojson, calculate_polygon_intersection_sqm

router = APIRouter(prefix="/simulation", tags=["Alternative Corridor Simulation"])


def _serialize_scenario(sc: RouteScenario) -> Dict[str, Any]:
    return {
        "id": sc.id,
        "project_id": sc.project_id,
        "route_id": sc.route_id,
        "scenario_code": sc.scenario_code,
        "scenario_title": sc.scenario_title,
        "corridor_width_m": sc.corridor_width_m,
        "route_length_km": sc.route_length_km,
        "affected_parcel_count": sc.affected_parcel_count,
        "affected_area_ha": sc.affected_area_ha,
        "residential_parcel_count": sc.residential_parcel_count,
        "agricultural_parcel_count": sc.agricultural_parcel_count,
        "other_parcel_count": sc.other_parcel_count,
        "environmental_overlap_count": sc.environmental_overlap_count,
        "document_risk_count": sc.document_risk_count,
        "estimated_acquisition_cost_cr": sc.estimated_acquisition_cost_cr,
        "overall_score": sc.overall_score,
        "score_explanation": sc.score_explanation,
        "route_geojson": json.loads(sc.route.route_geojson) if sc.route else None,
        "corridor_buffer_geojson": json.loads(sc.route.corridor_buffer_geojson) if sc.route and sc.route.corridor_buffer_geojson else None,
        "affected_parcels": [
            {
                "parcel_id": ap.parcel_id,
                "parcel_code": ap.parcel.parcel_code if ap.parcel else "",
                "survey_number": ap.parcel.survey_number if ap.parcel else "",
                "village": ap.parcel.village if ap.parcel else "",
                "land_classification": ap.parcel.land_classification if ap.parcel else "",
                "risk_category": ap.parcel.risk_category if ap.parcel else "MEDIUM",
                "intersection_area_sqm": ap.intersection_area_sqm,
                "intersection_percentage": ap.intersection_percentage,
                "estimated_compensation_cr": round(ap.estimated_compensation_inr / 1e7, 3),
            }
            for ap in sc.affected_parcels
        ],
    }


def _score_scenarios(scenarios: List[RouteScenario], w: DecisionWeights) -> List[Dict[str, Any]]:
    if not scenarios:
        return []

    max_res = max((s.residential_parcel_count for s in scenarios), default=1) or 1
    max_agr = max((s.agricultural_parcel_count for s in scenarios), default=1) or 1
    max_cost = max((s.estimated_acquisition_cost_cr for s in scenarios), default=1.0) or 1.0
    max_len = max((s.route_length_km for s in scenarios), default=1.0) or 1.0
    max_env = max((s.environmental_overlap_count for s in scenarios), default=1) or 1
    max_doc = max((s.document_risk_count for s in scenarios), default=1) or 1

    total_w = (
        w.lower_residential_impact
        + w.lower_agricultural_impact
        + w.lower_estimated_cost
        + w.shorter_route
        + w.lower_environmental_impact
        + w.lower_document_risk
    ) or 1.0

    results = []
    for s in scenarios:
        # Higher score = better suitability (100 = lowest impact across weighted criteria)
        s_res = 1.0 - (s.residential_parcel_count / max_res) * 0.8 if s.residential_parcel_count > 0 else 1.0
        s_agr = 1.0 - (s.agricultural_parcel_count / max_agr) * 0.8 if s.agricultural_parcel_count > 0 else 1.0
        s_cost = 1.0 - (s.estimated_acquisition_cost_cr / max_cost) * 0.8 if s.estimated_acquisition_cost_cr > 0 else 1.0
        s_len = 1.0 - (s.route_length_km / max_len) * 0.5
        s_env = 1.0 - (s.environmental_overlap_count / max_env) * 0.85 if s.environmental_overlap_count > 0 else 1.0
        s_doc = 1.0 - (s.document_risk_count / max_doc) * 0.85 if s.document_risk_count > 0 else 1.0

        weighted = (
            (s_res * w.lower_residential_impact)
            + (s_agr * w.lower_agricultural_impact)
            + (s_cost * w.lower_estimated_cost)
            + (s_len * w.shorter_route)
            + (s_env * w.lower_environmental_impact)
            + (s_doc * w.lower_document_risk)
        ) / total_w

        score = round(weighted * 100.0, 1)
        explanation = (
            f"{s.scenario_code} ({s.route_length_km} km, {s.corridor_width_m}m corridor) intersects "
            f"{s.affected_parcel_count} parcels ({s.residential_parcel_count} residential, {s.agricultural_parcel_count} agricultural), "
            f"{s.environmental_overlap_count} environmental zones, and {s.document_risk_count} high/medium document-risk parcels."
        )
        s.overall_score = score
        s.score_explanation = explanation
        results.append(_serialize_scenario(s))

    results.sort(key=lambda x: x["overall_score"], reverse=True)
    return results


@router.post("/create", status_code=status.HTTP_201_CREATED)
def create_scenario_simulation(
    payload: ScenarioCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_PLANNER])),
):
    route = db.query(ProposedRoute).filter(
        ProposedRoute.id == payload.route_id, ProposedRoute.project_id == payload.project_id
    ).first()
    if not route:
        raise HTTPException(status_code=404, detail="Proposed route not found for this project")

    buffer_str = create_corridor_buffer_geojson(route.route_geojson, payload.corridor_width_m)
    route.corridor_width_m = payload.corridor_width_m
    route.corridor_buffer_geojson = buffer_str

    # Replace existing scenario with same code in project if re-simulated
    existing = (
        db.query(RouteScenario)
        .filter(RouteScenario.project_id == payload.project_id, RouteScenario.scenario_code == payload.scenario_code)
        .first()
    )
    if existing:
        db.delete(existing)
        db.flush()

    scenario = RouteScenario(
        project_id=payload.project_id,
        route_id=route.id,
        scenario_code=payload.scenario_code,
        scenario_title=payload.scenario_title,
        corridor_width_m=payload.corridor_width_m,
        route_length_km=route.distance_km,
    )
    db.add(scenario)
    db.flush()

    parcels = db.query(LandParcel).filter(LandParcel.project_id == payload.project_id).all()
    total_area_sqm = 0.0
    total_comp_inr = 0.0
    res_count = 0
    agr_count = 0
    other_count = 0
    doc_risk_count = 0

    for p in parcels:
        inter_sqm = calculate_polygon_intersection_sqm(buffer_str, p.geometry_geojson)
        if inter_sqm > 0:
            pct = min(round((inter_sqm / max(p.land_extent_sqm, 1.0)) * 100.0, 1), 100.0)
            # RFCTLARR-inspired indicative pre-acquisition multiplier (2.0x guidance value for estimation only)
            acres_affected = inter_sqm / 4046.85642
            comp_inr = round(acres_affected * p.guidance_value_per_acre_inr * 2.0, 2)

            total_area_sqm += inter_sqm
            total_comp_inr += comp_inr

            cls_lower = p.land_classification.lower()
            if "residential" in cls_lower:
                res_count += 1
            elif "agricult" in cls_lower or "wet" in cls_lower or "dry" in cls_lower:
                agr_count += 1
            else:
                other_count += 1

            if p.risk_category in ("HIGH", "MEDIUM") or p.document_status != "Verified":
                doc_risk_count += 1

            db.add(
                AffectedParcel(
                    scenario_id=scenario.id,
                    parcel_id=p.id,
                    intersection_area_sqm=inter_sqm,
                    intersection_percentage=pct,
                    estimated_compensation_inr=comp_inr,
                    impact_severity="HIGH" if pct > 50 or "residential" in cls_lower else "MEDIUM",
                )
            )

    env_features = db.query(EnvironmentalFeature).filter(EnvironmentalFeature.project_id == payload.project_id).all()
    env_overlaps = 0
    for ef in env_features:
        if calculate_polygon_intersection_sqm(buffer_str, ef.geometry_geojson) > 0:
            env_overlaps += 1

    scenario.affected_parcel_count = res_count + agr_count + other_count
    scenario.affected_area_ha = round(total_area_sqm / 10000.0, 3)
    scenario.residential_parcel_count = res_count
    scenario.agricultural_parcel_count = agr_count
    scenario.other_parcel_count = other_count
    scenario.environmental_overlap_count = env_overlaps
    scenario.document_risk_count = doc_risk_count
    scenario.estimated_acquisition_cost_cr = round(total_comp_inr / 1e7, 2)

    db.commit()
    db.refresh(scenario)

    all_project_scenarios = db.query(RouteScenario).filter(RouteScenario.project_id == payload.project_id).all()
    _score_scenarios(all_project_scenarios, DecisionWeights())
    db.commit()
    db.refresh(scenario)

    log_audit(db, current_user.id, "SCENARIO_SIMULATED", "route_scenarios", scenario.id, {"code": scenario.scenario_code})
    return _serialize_scenario(scenario)


@router.post("/compare")
def compare_scenarios(
    payload: ScenarioCompareRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    scenarios = db.query(RouteScenario).filter(RouteScenario.project_id == payload.project_id).all()
    if not scenarios:
        return {"ranked_scenarios": [], "recommended_scenario": None, "advisory_note": "No route scenarios simulated yet."}

    ranked = _score_scenarios(scenarios, payload.weights)
    db.commit()
    top = ranked[0]
    advisory = (
        f"{top['scenario_code']} ({top['scenario_title']}) ranks highest (Score: {top['overall_score']}/100) "
        f"under the selected decision weights, affecting {top['affected_parcel_count']} parcels ({top['affected_area_ha']} ha) "
        f"with an indicative compensation estimate of ₹{top['estimated_acquisition_cost_cr']} Cr. "
        f"Field survey and statutory departmental verification remain mandatory prior to acquisition."
    )
    return {
        "ranked_scenarios": ranked,
        "recommended_scenario": top,
        "advisory_note": advisory,
    }


@router.get("/project/{project_id}")
def list_project_scenarios(
    project_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    scenarios = (
        db.query(RouteScenario)
        .filter(RouteScenario.project_id == project_id)
        .order_by(RouteScenario.scenario_code.asc())
        .all()
    )
    return [_serialize_scenario(s) for s in scenarios]


@router.get("/{scenario_id}")
def get_scenario(
    scenario_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    sc = db.query(RouteScenario).filter(RouteScenario.id == scenario_id).first()
    if not sc:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return _serialize_scenario(sc)
