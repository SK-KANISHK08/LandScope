import json
from sqlalchemy.orm import Session
from app.core.security import get_password_hash
from app.models.user_models import Role, Department, User, Notification
from app.models.project_models import Project, ProjectLocation
from app.models.land_models import LandParcel, LandOwnerAsRecorded, ParcelRelationship
from app.models.document_models import LandDocument, ExtractedDocumentField, DocumentInconsistency
from app.models.gis_route_models import EnvironmentalFeature
from app.models.review_report_models import DepartmentReview

ROLES_DATA = [
    ("Administrator", "Manage users, roles, projects, and demonstration datasets."),
    ("Project Planner", "Register projects, create alternative routes, run simulations, and generate reports."),
    ("Land Records Officer", "Upload documents, investigate records, verify extracted fields, and flag discrepancies."),
    ("GIS Officer", "Manage map layers, inspect parcels, import GeoJSON, and analyze spatial impact."),
    ("Department Reviewer", "Review assigned projects, submit department observations, and request clarifications."),
]

DEPARTMENTS_DATA = [
    ("REV", "Revenue and Land Administration", "Review recorded land ownership, Patta/Chitta/Adangal records, and acquisition notifications."),
    ("SLR", "Survey and Land Records", "Verify survey numbers, subdivision boundaries, FMB sketches, and parcel extent."),
    ("PWD", "Public Works Department", "Assess structural alignment feasibility and public building interfaces."),
    ("HWY", "Highways Department", "Evaluate road corridor width, junction geometry, and right-of-way requirements."),
    ("RLY", "Railways", "Assess rail corridor clearances, level crossings, and railway land boundaries."),
    ("TRN", "Transport Department", "Evaluate regional traffic flow, multimodal connectivity, and public transit impact."),
    ("URP", "Urban and Rural Planning", "Verify master plan zoning compliance and urban expansion compatibility."),
    ("ENV", "Environment and Forest Department", "Assess forest boundaries, wetlands, eco-sensitive zones, and environmental clearance triggers."),
    ("WRD", "Water Resources Department", "Examine river, lake, tank, and irrigation canal crossings and floodways."),
    ("ENE", "Electricity and Energy Department", "Identify high-tension transmission corridors, substations, and utility shifting needs."),
    ("RDR", "Rural Development and Panchayat Raj", "Review village panchayat roads, community assets, and rural livelihood impacts."),
    ("MUN", "Municipal Administration", "Review municipal limits, urban drainage, and civic utility alignments."),
    ("IND", "Industries and Commerce", "Assess industrial estate connectivity, SIPCOT corridors, and economic impact."),
    ("DIS", "Disaster Management", "Evaluate flood-prone zones, coastal/cyclone vulnerability, and hazard exposure."),
    ("FIN", "Finance and Treasury", "Scrutinize estimated land compensation budgets, contingency allocations, and fiscal viability."),
]

def seed_all(db: Session):
    # 1. Seed Roles
    role_map = {}
    for name, desc in ROLES_DATA:
        role = db.query(Role).filter(Role.name == name).first()
        if not role:
            role = Role(name=name, description=desc)
            db.add(role)
            db.flush()
        role_map[name] = role

    # 2. Seed All 15 Departments
    dept_map = {}
    for code, name, purpose in DEPARTMENTS_DATA:
        dept = db.query(Department).filter(Department.code == code).first()
        if not dept:
            dept = Department(
                code=code,
                name=name,
                purpose=purpose,
                checklist_template=json.dumps([
                    f"Verify {name} spatial overlap along proposed corridor",
                    "Cross-check flagged discrepancies in revenue/GIS records",
                    "Record formal pre-acquisition observations (non-statutory advisory)",
                ]),
                required_documents=json.dumps(["Corridor Alignment Map", "Affected Parcel Schedule", "Preliminary Risk Brief"]),
            )
            db.add(dept)
            db.flush()
        dept_map[code] = dept

    # 3. Seed Demo Users for all 5 Roles (Password: Admin@123)
    demo_users = [
        ("Aravind Swaminathan", "admin@landscope.gov.in", "Chief System Administrator", "Administrator", "REV"),
        ("Priya Dharshini", "planner@landscope.gov.in", "Senior Infrastructure Planner", "Project Planner", "HWY"),
        ("Karthikeyan R", "records@landscope.gov.in", "Special Tahsildar (Land Records)", "Land Records Officer", "REV"),
        ("Meenakshi Sundaram", "gis@landscope.gov.in", "Senior GIS & Spatial Analyst", "GIS Officer", "SLR"),
        ("Senthil Kumar", "reviewer@landscope.gov.in", "Superintending Engineer (Review)", "Department Reviewer", "ENV"),
    ]
    admin_user = None
    for full_name, email, designation, role_name, dept_code in demo_users:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(
                full_name=full_name,
                email=email,
                hashed_password=get_password_hash("Admin@123"),
                designation=designation,
                role_id=role_map[role_name].id,
                department_id=dept_map[dept_code].id,
                is_active=True,
            )
            db.add(user)
            db.flush()
        if role_name == "Administrator":
            admin_user = user

    # 4. Seed Demonstration Project: Chennai to Kavaraipettai Highway Demonstration
    demo_code = "DEMO-NH16-CHN-KVP"
    project = db.query(Project).filter(Project.project_code == demo_code).first()
    if not project:
        project = Project(
            project_code=demo_code,
            name="Chennai to Kavaraipettai Highway Demonstration [DEMO DATA]",
            category="National highways",
            description="DEMO DATA: Pre-acquisition intelligence and corridor impact assessment along the NH-16 northern corridor connecting Chennai (Madhavaram/Red Hills) to Kavaraipettai, Thiruvallur District.",
            responsible_department="Highways Department",
            infrastructure_type="6-Lane Divided Highway Widening & Bypass",
            corridor_width_m=60.0,
            estimated_length_km=36.4,
            required_land_area_ha=142.5,
            priority="High",
            estimated_budget_cr=680.0,
            start_date="2026-06-01",
            expected_completion_date="2028-12-31",
            status="Under Analysis",
            is_demo_data=True,
            created_by=admin_user.id if admin_user else None,
            assigned_user_ids=json.dumps([1, 2, 3, 4, 5]),
        )
        db.add(project)
        db.flush()

        # Exact Chennai -> Kavaraipettai Coordinates
        db.add(
            ProjectLocation(
                project_id=project.id,
                start_location_name="Chennai, Tamil Nadu, India",
                destination_location_name="Kavaraipettai, Tamil Nadu, India",
                start_lat=13.0827,
                start_lng=80.2707,
                dest_lat=13.3665,
                dest_lng=80.1456,
                resolved_start_display="Chennai, Chennai District, Tamil Nadu, India",
                resolved_dest_display="Kavaraipettai, Gummidipoondi Taluk, Thiruvallur District, Tamil Nadu, India",
            )
        )

        # Clearly labelled Fictional Demonstration GeoJSON Parcels along Chennai - Kavaraipettai
        demo_parcels = [
            {
                "code": "DEMO-PCL-101",
                "survey": "142/1A",
                "sub": "1A",
                "village": "Red Hills (DEMO)",
                "taluk": "Madhavaram",
                "district": "Tiruvallur",
                "class": "Residential",
                "acres": 1.85,
                "sqm": 7486.7,
                "risk": "HIGH",
                "doc_status": "Discrepancy Flagged",
                "owner": "Demo Landholder A (Fictional Record)",
                "lat": 13.1865,
                "lng": 80.1840,
            },
            {
                "code": "DEMO-PCL-102",
                "survey": "218/2B",
                "sub": "2B",
                "village": "Padianallur (DEMO)",
                "taluk": "Ponneri",
                "district": "Tiruvallur",
                "class": "Agricultural",
                "acres": 4.20,
                "sqm": 16996.8,
                "risk": "MEDIUM",
                "doc_status": "Awaiting Verification",
                "owner": "Demo Landholder B (Fictional Record)",
                "lat": 13.2140,
                "lng": 80.1725,
            },
            {
                "code": "DEMO-PCL-103",
                "survey": "89/4",
                "sub": "4",
                "village": "Karanodai (DEMO)",
                "taluk": "Ponneri",
                "district": "Tiruvallur",
                "class": "Agricultural",
                "acres": 6.10,
                "sqm": 24685.8,
                "risk": "LOW",
                "doc_status": "Verified",
                "owner": "Demo Landholder C (Fictional Record)",
                "lat": 13.2520,
                "lng": 80.1610,
            },
            {
                "code": "DEMO-PCL-104",
                "survey": "305/1C",
                "sub": "1C",
                "village": "Kavaraipettai (DEMO)",
                "taluk": "Gummidipoondi",
                "district": "Tiruvallur",
                "class": "Residential",
                "acres": 2.40,
                "sqm": 9712.5,
                "risk": "HIGH",
                "doc_status": "Discrepancy Flagged",
                "owner": "Demo Landholder D (Fictional Record)",
                "lat": 13.3580,
                "lng": 80.1480,
            },
        ]

        created_parcels = []
        for idx, dp in enumerate(demo_parcels):
            d = 0.0035
            poly = {
                "type": "Polygon",
                "coordinates": [[
                    [dp["lng"] - d, dp["lat"] - d],
                    [dp["lng"] + d, dp["lat"] - d],
                    [dp["lng"] + d, dp["lat"] + d],
                    [dp["lng"] - d, dp["lat"] + d],
                    [dp["lng"] - d, dp["lat"] - d],
                ]],
            }
            parcel = LandParcel(
                parcel_code=dp["code"],
                project_id=project.id,
                survey_number=dp["survey"],
                subdivision_number=dp["sub"],
                village=dp["village"],
                taluk=dp["taluk"],
                district=dp["district"],
                land_classification=dp["class"],
                land_extent_acres=dp["acres"],
                land_extent_sqm=dp["sqm"],
                document_status=dp["doc_status"],
                risk_category=dp["risk"],
                geometry_geojson=json.dumps(poly),
                centroid_lat=dp["lat"],
                centroid_lng=dp["lng"],
                is_demo_data=True,
            )
            db.add(parcel)
            db.flush()
            created_parcels.append(parcel)

            db.add(
                LandOwnerAsRecorded(
                    parcel_id=parcel.id,
                    recorded_name=dp["owner"],
                    relationship_detail="Recorded in DEMO Patta Register",
                    share_percentage=100.0,
                    source_record_type="Patta (DEMO)",
                    is_demo_data=True,
                )
            )

        # Seed Demo Document with Mismatch for Investigation Testing
        doc1 = LandDocument(
            project_id=project.id,
            parcel_id=created_parcels[0].id,
            document_category="Patta",
            file_name="DEMO_Patta_Survey_142_1A.pdf",
            stored_file_path="sample_data/documents/demo_patta_101.txt",
            file_type="PDF",
            file_size_bytes=24580,
            raw_extracted_text="DEMO PATTA EXTRACT - Survey No: 142/1A, Village: Red Hills, Extent: 1.85 Acres, Recorded Name: Demo Landholder A",
            ocr_confidence=94.2,
            verification_status="Discrepancy Flagged",
            uploaded_by=admin_user.id if admin_user else None,
            is_demo_data=True,
        )
        db.add(doc1)
        db.flush()

        db.add(
            ExtractedDocumentField(
                document_id=doc1.id,
                document_number="PAT-DEMO-2026-142",
                document_type="Patta",
                survey_number="142/1A",
                subdivision_number="1A",
                recorded_owner_name="Demo Landholder A",
                village="Red Hills (DEMO)",
                taluk="Madhavaram",
                district="Tiruvallur",
                land_extent="1.85 Acres",
                land_classification="Residential",
                registration_date="2021-04-15",
                issuing_authority="Tahsildar, Madhavaram (DEMO)",
                ai_summary="DEMO DATA: Patta extent (1.85 acres) conflicts with linked Sale Deed extent (1.40 acres).",
            )
        )

        db.add(
            DocumentInconsistency(
                document_id=doc1.id,
                project_id=project.id,
                issue_type="Inconsistent land extent",
                severity="HIGH",
                description="DEMO DATA: Patta lists 1.85 acres for Survey 142/1A whereas supporting sale deed notes 1.40 acres.",
                is_resolved=False,
            )
        )

        # Seed Demo Environmental Feature (Kosasthalaiyar River Crossing)
        env_poly = {
            "type": "Polygon",
            "coordinates": [[
                [80.1550, 13.2450],
                [80.1750, 13.2450],
                [80.1750, 13.2580],
                [80.1550, 13.2580],
                [80.1550, 13.2450],
            ]],
        }
        db.add(
            EnvironmentalFeature(
                project_id=project.id,
                feature_name="Kosasthalaiyar River Floodplain Buffer (DEMO)",
                feature_category="River",
                severity="HIGH",
                source_dataset="DEMO Hydrological Overlay",
                required_review="Water Resources Department & State Environment Impact Assessment",
                geometry_geojson=json.dumps(env_poly),
                is_demo_data=True,
            )
        )

        # Initialize Department Reviews for Demo Project
        for code in ["REV", "SLR", "HWY", "ENV", "WRD", "FIN", "DIS"]:
            db.add(
                DepartmentReview(
                    project_id=project.id,
                    department_id=dept_map[code].id,
                    review_status="Under Review" if code in ["REV", "HWY"] else "Not Started",
                    risk_observations="DEMO DATA: Awaiting field survey cross-verification." if code == "REV" else None,
                )
            )

        db.add(
            Notification(
                user_id=admin_user.id if admin_user else None,
                project_id=project.id,
                title="Land Extent Discrepancy Flagged [DEMO]",
                message="Survey 142/1A in Red Hills (DEMO) has an unresolved 0.45-acre extent mismatch.",
                severity="critical",
            )
        )

    db.commit()