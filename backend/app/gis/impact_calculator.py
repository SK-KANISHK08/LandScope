import json
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.land_models import LandParcel
from app.models.gis_route_models import EnvironmentalFeature, RouteScenario
from app.models.assessment_models import SocialImpactAssessment
from app.gis.spatial_engine import calculate_polygon_intersection_sqm


def compute_social_impact(
    db: Session, project_id: int, scenario_id: Optional[int] = None
) -> Dict[str, Any]:
    """
    Analyses residential parcels, agricultural land, potential livelihood impacts,
    and indicative affected households from stored parcel or scenario data.
    """
    scenario = None
    if scenario_id:
        scenario = db.query(RouteScenario).filter(RouteScenario.id == scenario_id).first()
    else:
        scenario = (
            db.query(RouteScenario)
            .filter(RouteScenario.project_id == project_id)
            .order_by(RouteScenario.overall_score.desc())
            .first()
        )

    if scenario and scenario.affected_parcels:
        target_parcels = [ap.parcel for ap in scenario.affected_parcels if ap.parcel]
        scope_label = f"{scenario.scenario_code}: {scenario.scenario_title}"
    else:
        target_parcels = db.query(LandParcel).filter(LandParcel.project_id == project_id).all()
        scope_label = "All Registered Project Study-Area Parcels"

    res_parcels = [p for p in target_parcels if "residential" in p.land_classification.lower()]
    agr_parcels = [
        p for p in target_parcels
        if any(k in p.land_classification.lower() for k in ("agricult", "wet", "dry"))
    ]

    # Indicative household estimation: ~4 households per affected residential acre (minimum 1 per residential parcel)
    est_households = sum(max(1, int(round(p.land_extent_acres * 4))) for p in res_parcels)
    agr_acres = round(sum(p.land_extent_acres for p in agr_parcels), 2)
    res_acres = round(sum(p.land_extent_acres for p in res_parcels), 2)

    if len(res_parcels) >= 3 or est_households >= 15:
        livelihood_level = "HIGH"
    elif len(res_parcels) >= 1 or agr_acres >= 5.0:
        livelihood_level = "MODERATE"
    else:
        livelihood_level = "LOW"

    rehab_zones = sorted({f"{p.village} (Survey {p.survey_number})" for p in res_parcels + agr_parcels})

    advisory = (
        "Pre-acquisition screening indicator only. Does not replace a statutory Social Impact Assessment (SIA) "
        "or Rehabilitation & Resettlement (R&R) survey mandated under applicable land acquisition law."
    )

    db.query(SocialImpactAssessment).filter(SocialImpactAssessment.project_id == project_id).delete()
    sia = SocialImpactAssessment(
        project_id=project_id,
        scenario_id=scenario.id if scenario else None,
        affected_residential_parcels=len(res_parcels),
        affected_agricultural_parcels=len(agr_parcels),
        estimated_affected_households=est_households,
        livelihood_impact_level=livelihood_level,
        rehabilitation_zones=json.dumps(rehab_zones),
        advisory_note=advisory,
    )
    db.add(sia)
    db.commit()

    return {
        "project_id": project_id,
        "analysis_scope": scope_label,
        "affected_residential_parcels": len(res_parcels),
        "residential_area_acres": res_acres,
        "affected_agricultural_parcels": len(agr_parcels),
        "agricultural_area_acres": agr_acres,
        "estimated_affected_households": est_households,
        "livelihood_impact_level": livelihood_level,
        "rehabilitation_zones": rehab_zones,
        "advisory_note": advisory,
    }


def compute_environmental_analysis(db: Session, project_id: int) -> Dict[str, Any]:
    """
    Performs spatial GIS intersection between environmental features (rivers, lakes, forests,
    protected/ecological zones) and project parcels / simulated route corridors.
    """
    env_features = db.query(EnvironmentalFeature).filter(EnvironmentalFeature.project_id == project_id).all()
    parcels = db.query(LandParcel).filter(LandParcel.project_id == project_id).all()
    scenarios = db.query(RouteScenario).filter(RouteScenario.project_id == project_id).all()

    findings: List[Dict[str, Any]] = []
    for ef in env_features:
        overlapping_parcels = []
        for p in parcels:
            inter_sqm = calculate_polygon_intersection_sqm(ef.geometry_geojson, p.geometry_geojson)
            if inter_sqm > 0:
                overlapping_parcels.append(f"{p.parcel_code} (Survey {p.survey_number})")

        overlapping_scenarios = []
        for sc in scenarios:
            if sc.route and sc.route.corridor_buffer_geojson:
                if calculate_polygon_intersection_sqm(ef.geometry_geojson, sc.route.corridor_buffer_geojson) > 0:
                    overlapping_scenarios.append(sc.scenario_code)

        findings.append({
            "id": ef.id,
            "affected_location": ef.feature_name,
            "impact_category": ef.feature_category,
            "severity": ef.severity,
            "related_parcels": overlapping_parcels,
            "intersecting_scenarios": overlapping_scenarios,
            "source_dataset": ef.source_dataset,
            "required_review": ef.required_review or "Environment & Forest Department Screening",
        })

    return {
        "project_id": project_id,
        "total_environmental_zones": len(findings),
        "findings": findings,
        "advisory_note": "GIS overlay screening only; does not constitute statutory Environmental Clearance (EC) or CRZ/Forest approval.",
    }