import os
import uuid
from datetime import datetime, timezone
from typing import Tuple
from sqlalchemy.orm import Session

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.charts.barcharts import VerticalBarChart

from app.core.config import settings
from app.models.project_models import Project
from app.models.land_models import LandParcel
from app.models.document_models import LandDocument, DocumentInconsistency
from app.models.gis_route_models import RouteScenario
from app.models.review_report_models import DepartmentReview
from app.ai.risk_engine import evaluate_project_risk
from app.gis.impact_calculator import compute_social_impact, compute_environmental_analysis
from app.ai.recommendation_engine import generate_project_recommendation


def _build_risk_bar_chart(low_cnt: int, med_cnt: int, high_cnt: int) -> Drawing:
    drawing = Drawing(420, 140)
    bc = VerticalBarChart()
    bc.x = 55
    bc.y = 25
    bc.height = 95
    bc.width = 300
    bc.data = [[low_cnt, med_cnt, high_cnt]]
    bc.strokeColor = colors.black
    bc.valueAxis.valueMin = 0
    bc.valueAxis.valueMax = max(low_cnt, med_cnt, high_cnt, 1) + 1
    bc.valueAxis.valueStep = 1
    bc.categoryAxis.categoryNames = ["LOW RISK", "MEDIUM RISK", "HIGH RISK"]
    bc.bars[0].fillColor = colors.HexColor("#1d4ed8")
    drawing.add(bc)
    return drawing


def generate_pdf_report(db: Session, project_id: int, report_type: str) -> Tuple[str, str]:
    """
    Compiles a structured government-style PDF decision-support report using ReportLab.
    Returns (report_code, file_path).
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise ValueError("Project not found")

    report_code = f"RPT-{project.project_code}-{uuid.uuid4().hex[:5].upper()}"
    filename = f"{report_code}.pdf"
    file_path = os.path.join(settings.REPORTS_DIR, filename)

    parcels = db.query(LandParcel).filter(LandParcel.project_id == project_id).all()
    docs = db.query(LandDocument).filter(LandDocument.project_id == project_id).all()
    issues = db.query(DocumentInconsistency).filter(DocumentInconsistency.project_id == project_id).all()
    scenarios = db.query(RouteScenario).filter(RouteScenario.project_id == project_id).all()
    reviews = db.query(DepartmentReview).filter(DepartmentReview.project_id == project_id).all()
    risk_data = evaluate_project_risk(db, project_id)
    social_data = compute_social_impact(db, project_id)
    env_data = compute_environmental_analysis(db, project_id)
    rec_data = generate_project_recommendation(db, project_id)

    doc = SimpleDocTemplate(
        file_path,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "GovTitle",
        parent=styles["Heading1"],
        fontSize=15,
        textColor=colors.HexColor("#0f2342"),
        spaceAfter=4,
    )
    h2_style = ParagraphStyle(
        "GovH2",
        parent=styles["Heading2"],
        fontSize=11,
        textColor=colors.HexColor("#1e3a8a"),
        spaceBefore=10,
        spaceAfter=4,
    )
    body = ParagraphStyle("GovBody", parent=styles["Normal"], fontSize=9, leading=13)
    small_note = ParagraphStyle("GovNote", parent=styles["Normal"], fontSize=8, textColor=colors.HexColor("#475569"), leading=11)

    story = []

    # 1. Header Banner Metadata
    story.append(Paragraph("LANDSCOPE AI — PRE-ACQUISITION LAND INTELLIGENCE REPORT", title_style))
    story.append(
        Paragraph(
            f"<b>Report Type:</b> {report_type} &nbsp;|&nbsp; <b>Report ID:</b> {report_code} &nbsp;|&nbsp; "
            f"<b>Date (UTC):</b> {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')}",
            small_note,
        )
    )
    story.append(Spacer(1, 6))

    # 2. Project Overview Table
    story.append(Paragraph("1. Project & Corridor Baseline Details", h2_style))
    loc = project.locations[0] if project.locations else None
    proj_rows = [
        ["Project ID", project.project_code, "Category", project.category],
        ["Project Name", project.name, "Status", project.status],
        ["Department", project.responsible_department, "Corridor Width", f"{project.corridor_width_m} m"],
        ["Start Location", loc.start_location_name if loc else "—", "Destination", loc.destination_location_name if loc else "—"],
        ["Est. Length", f"{project.estimated_length_km} km", "Required Area", f"{project.required_land_area_ha} ha"],
        ["Indicative Budget", f"INR {project.estimated_budget_cr} Cr", "Data Classification", "DEMO DATA" if project.is_demo_data else "Project Record"],
    ]
    t_proj = Table(proj_rows, colWidths=[34 * mm, 56 * mm, 34 * mm, 54 * mm])
    t_proj.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f1f5f9")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("PADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t_proj)

    # 3. Executive Recommendation Summary
    story.append(Paragraph("2. Decision-Support Executive Summary", h2_style))
    story.append(Paragraph(rec_data["executive_summary"], body))

    # 4. Parcel & Risk Distribution Chart + Table
    story.append(Paragraph("3. Land Parcel & Risk Assessment Summary", h2_style))
    low_c = sum(1 for p in parcels if p.risk_category == "LOW")
    med_c = sum(1 for p in parcels if p.risk_category == "MEDIUM")
    high_c = sum(1 for p in parcels if p.risk_category == "HIGH")
    story.append(
        Paragraph(
            f"Overall Risk Score: <b>{risk_data['overall_risk_score']}/100 ({risk_data['risk_category']})</b>. "
            f"Total Parcels: {len(parcels)} (High: {high_c}, Medium: {med_c}, Low: {low_c}). "
            f"Uploaded Documents: {len(docs)}; Flagged Inconsistencies: {len(issues)}.",
            body,
        )
    )
    story.append(Spacer(1, 4))
    story.append(_build_risk_bar_chart(low_c, med_c, high_c))

    if parcels:
        p_rows = [["Parcel ID", "Survey No", "Village", "Classification", "Extent (Ac)", "Doc Status", "Risk"]]
        for p in parcels[:12]:
            p_rows.append([
                p.parcel_code,
                p.survey_number,
                p.village[:18],
                p.land_classification,
                str(p.land_extent_acres),
                p.document_status,
                p.risk_category,
            ])
        t_parcels = Table(p_rows, colWidths=[26 * mm, 22 * mm, 28 * mm, 26 * mm, 20 * mm, 36 * mm, 20 * mm])
        t_parcels.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f2342")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("FONTSIZE", (0, 0), (-1, -1), 7.5),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t_parcels)

    # 5. Alternative Route Scenarios Table
    story.append(Paragraph("4. Alternative Corridor Scenario Comparison", h2_style))
    if scenarios:
        s_rows = [["Scenario", "Length (km)", "Affected Parcels", "Area (ha)", "Res / Agr", "Est. Cost (Cr)", "Score"]]
        for s in scenarios:
            s_rows.append([
                f"{s.scenario_code}: {s.scenario_title[:20]}",
                str(s.route_length_km),
                str(s.affected_parcel_count),
                str(s.affected_area_ha),
                f"{s.residential_parcel_count} / {s.agricultural_parcel_count}",
                f"INR {s.estimated_acquisition_cost_cr}",
                f"{s.overall_score}/100",
            ])
        t_scen = Table(s_rows, colWidths=[44 * mm, 20 * mm, 24 * mm, 20 * mm, 22 * mm, 26 * mm, 22 * mm])
        t_scen.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("FONTSIZE", (0, 0), (-1, -1), 7.5),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t_scen)
    else:
        story.append(Paragraph("No alternative route scenarios simulated for this project yet.", body))

    # 6. Social, Environmental & Department Reviews
    story.append(Paragraph("5. Social, Environmental & Inter-Departmental Review Status", h2_style))
    story.append(
        Paragraph(
            f"<b>Social Screening:</b> {social_data['affected_residential_parcels']} residential parcels "
            f"(~{social_data['estimated_affected_households']} indicative households), "
            f"{social_data['affected_agricultural_parcels']} agricultural parcels. "
            f"<b>Environmental Overlaps:</b> {env_data['total_environmental_zones']} sensitive zone(s) identified.",
            body,
        )
    )
    if reviews:
        r_rows = [["Department", "Review Status", "Observations"]]
        for r in reviews:
            dname = r.department.name if r.department else f"Dept #{r.department_id}"
            r_rows.append([dname, r.review_status, (r.risk_observations or "Pending submission")[:65]])
        t_rev = Table(r_rows, colWidths=[56 * mm, 38 * mm, 84 * mm])
        t_rev.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("FONTSIZE", (0, 0), (-1, -1), 7.5),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(Spacer(1, 4))
        story.append(t_rev)

    # 7. Recommended Next Actions & Mandatory Statutory Limitations
    story.append(Paragraph("6. Recommended Next Actions & Analytical Limitations", h2_style))
    for step in rec_data["suggested_next_steps"][:6]:
        story.append(Paragraph(f"• {step}", body))
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "<b>LIMITATIONS & STATUTORY DISCLAIMER:</b> Generated by LANDSCOPE AI for pre-acquisition planning and "
            "decision support only. OCR extractions, spatial buffer intersections, and risk scores do NOT establish "
            "legal land ownership, replace official Taluk/Sub-Registrar verification, authorize land acquisition, "
            "or constitute statutory environmental or social impact clearance.",
            small_note,
        )
    )

    doc.build(story)
    return report_code, file_path