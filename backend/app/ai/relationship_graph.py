from collections import defaultdict
from typing import Dict, Any, List, Optional
import networkx as nx
from sqlalchemy.orm import Session
from app.models.project_models import Project
from app.models.land_models import LandParcel, ParcelRelationship
from app.models.document_models import LandDocument, DocumentInconsistency
from app.models.review_report_models import DepartmentReview


def build_project_relationship_graph(
    db: Session, project_id: int, focus_parcel_id: Optional[int] = None
) -> Dict[str, Any]:
    """
    Constructs a NetworkX graph strictly from stored database entities for the given project
    and detects real structural/record anomalies without fabricating connections.
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        return {"nodes": [], "edges": [], "anomalies": []}

    G = nx.MultiDiGraph()
    anomalies: List[Dict[str, str]] = []

    proj_node = f"project_{project.id}"
    G.add_node(
        proj_node,
        label=f"{project.project_code}",
        sublabel=project.name,
        node_type="project",
        risk="LOW",
    )

    parcels = db.query(LandParcel).filter(LandParcel.project_id == project_id).all()
    documents = db.query(LandDocument).filter(LandDocument.project_id == project_id).all()
    inconsistencies = (
        db.query(DocumentInconsistency)
        .filter(DocumentInconsistency.project_id == project_id, DocumentInconsistency.is_resolved == False)  # noqa: E712
        .all()
    )
    reviews = (
        db.query(DepartmentReview)
        .filter(DepartmentReview.project_id == project_id, DepartmentReview.risk_observations != None)  # noqa: E711
        .all()
    )

    survey_map = defaultdict(list)
    parcel_code_seen = defaultdict(list)

    for p in parcels:
        p_node = f"parcel_{p.id}"
        G.add_node(
            p_node,
            label=f"Parcel {p.parcel_code}",
            sublabel=f"Survey {p.survey_number} • {p.village}",
            node_type="parcel",
            risk=p.risk_category,
            parcel_id=p.id,
        )
        G.add_edge(p_node, proj_node, relation="WITHIN_CORRIDOR_AREA", conflict=False)

        survey_key = f"{p.village.lower()}::{p.survey_number.lower()}"
        survey_map[survey_key].append(p)
        parcel_code_seen[p.parcel_code].append(p)

        # Link Recorded Owners
        for owner in p.recorded_owners:
            o_node = f"owner_{owner.id}"
            G.add_node(
                o_node,
                label=owner.recorded_name,
                sublabel=f"Share: {owner.share_percentage}% ({owner.source_record_type or 'Record'})",
                node_type="owner",
                risk="LOW",
            )
            G.add_edge(o_node, p_node, relation="RECORDED_CLAIMANT", conflict=False)

        # Check Missing Document Relationships
        linked_docs = [d for d in documents if d.parcel_id == p.id]
        if not linked_docs:
            anomalies.append({
                "type": "Missing document relationship",
                "severity": "MEDIUM",
                "entity": f"{p.parcel_code} (Survey {p.survey_number})",
                "detail": "No Patta, Chitta, Adangal, or Sale Deed is linked to this parcel in the repository.",
            })

    # Detect Repeated Survey References & Duplicate Parcel Records
    for s_key, plist in survey_map.items():
        if len(plist) > 1:
            codes = ", ".join(x.parcel_code for x in plist)
            anomalies.append({
                "type": "Repeated survey reference",
                "severity": "MEDIUM",
                "entity": plist[0].survey_number,
                "detail": f"Survey number '{plist[0].survey_number}' in {plist[0].village} appears across multiple parcels ({codes}). Verify subdivision boundaries.",
            })
            for i in range(len(plist) - 1):
                G.add_edge(
                    f"parcel_{plist[i].id}",
                    f"parcel_{plist[i + 1].id}",
                    relation="SHARED_SURVEY_REF",
                    conflict=True,
                )

    for code, plist in parcel_code_seen.items():
        if len(plist) > 1:
            anomalies.append({
                "type": "Duplicate parcel record",
                "severity": "HIGH",
                "entity": code,
                "detail": f"Duplicate parcel identifier '{code}' found {len(plist)} times.",
            })

    # Link Documents & Unresolved Verifications
    for d in documents:
        d_node = f"doc_{d.id}"
        has_issue = d.verification_status in ("Discrepancy Flagged", "Unreadable")
        G.add_node(
            d_node,
            label=f"{d.document_category}: {d.file_name[:22]}",
            sublabel=f"Status: {d.verification_status}",
            node_type="document",
            risk="HIGH" if has_issue else ("MEDIUM" if d.verification_status == "Awaiting Verification" else "LOW"),
        )
        if d.parcel_id:
            G.add_edge(d_node, f"parcel_{d.parcel_id}", relation="EVIDENCE_FOR", conflict=has_issue)
        else:
            G.add_edge(d_node, proj_node, relation="UNLINKED_PROJECT_DOC", conflict=True)
            anomalies.append({
                "type": "Missing document relationship",
                "severity": "MEDIUM",
                "entity": d.file_name,
                "detail": "Uploaded document is not linked to a specific land parcel record.",
            })

        if d.verification_status != "Verified":
            anomalies.append({
                "type": "Unresolved verification relationship",
                "severity": "HIGH" if has_issue else "MEDIUM",
                "entity": d.file_name,
                "detail": f"Document verification status is '{d.verification_status}'. Officer sign-off pending.",
            })

    # Link Document Inconsistencies
    for inc in inconsistencies:
        inc_node = f"inc_{inc.id}"
        G.add_node(
            inc_node,
            label=f"Conflict: {inc.issue_type}",
            sublabel=inc.description[:45],
            node_type="inconsistency",
            risk=inc.severity,
        )
        G.add_edge(inc_node, f"doc_{inc.document_id}", relation="FLAGGED_ON", conflict=True)
        anomalies.append({
            "type": "Conflicting record information",
            "severity": inc.severity,
            "entity": inc.issue_type,
            "detail": inc.description,
        })

    # Link Department Observations
    for rev in reviews:
        rev_node = f"obs_{rev.id}"
        dept_name = rev.department.name if rev.department else f"Dept #{rev.department_id}"
        G.add_node(
            rev_node,
            label=f"Obs: {dept_name[:24]}",
            sublabel=(rev.risk_observations or "")[:45],
            node_type="observation",
            risk="MEDIUM",
        )
        G.add_edge(rev_node, proj_node, relation="DEPT_OBSERVATION", conflict=False)

    # Filter subgraph if a specific parcel is focused
    if focus_parcel_id:
        target = f"parcel_{focus_parcel_id}"
        if target in G:
            undirected = G.to_undirected()
            neighbors = set(nx.single_source_shortest_path_length(undirected, target, cutoff=2).keys())
            G = G.subgraph(neighbors).copy()

    # Deterministic layered layout positions for React Flow
    type_columns = {
        "owner": 0,
        "document": 1,
        "inconsistency": 1,
        "parcel": 2,
        "project": 3,
        "observation": 4,
    }
    col_counts = defaultdict(int)
    nodes_out = []
    for node_id, attrs in G.nodes(data=True):
        ntype = attrs.get("node_type", "parcel")
        col = type_columns.get(ntype, 2)
        row = col_counts[col]
        col_counts[col] += 1
        nodes_out.append({
            "id": node_id,
            "type": "default",
            "position": {"x": col * 260 + 40, "y": row * 115 + 40},
            "data": {
                "label": attrs.get("label", node_id),
                "sublabel": attrs.get("sublabel", ""),
                "node_type": ntype,
                "risk": attrs.get("risk", "LOW"),
                "parcel_id": attrs.get("parcel_id"),
            },
        })

    edges_out = []
    for idx, (u, v, attrs) in enumerate(G.edges(data=True)):
        edges_out.append({
            "id": f"e_{u}_{v}_{idx}",
            "source": u,
            "target": v,
            "label": attrs.get("relation", ""),
            "animated": bool(attrs.get("conflict")),
            "style": {"stroke": "#dc2626" if attrs.get("conflict") else "#475569"},
        })

    return {
        "nodes": nodes_out,
        "edges": edges_out,
        "anomalies": anomalies,
        "stats": {
            "total_nodes": len(nodes_out),
            "total_edges": len(edges_out),
            "anomaly_count": len(anomalies),
        },
    }