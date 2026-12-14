import json
import re
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.document_models import LandDocument, ExtractedDocumentField, DocumentInconsistency
from app.models.land_models import LandParcel


def _regex_extract(text: str, doc_category: str) -> Dict[str, Optional[str]]:
    def find(patterns: List[str]) -> Optional[str]:
        for pat in patterns:
            m = re.search(pat, text, flags=re.IGNORECASE)
            if m:
                return m.group(1).strip().rstrip(".,;")
        return None

    return {
        "document_number": find([
            r"(?:Document|Patta|Chitta|Deed|Ref)\s*(?:No|Number|#)[:\-\s]+([A-Z0-9\-\/]+)",
        ]),
        "document_type": doc_category,
        "survey_number": find([
            r"Survey\s*(?:No|Number|#)[:\-\s]+([0-9]+[\/A-Z0-9\-]*)",
            r"S\.No[:\-\s]+([0-9]+[\/A-Z0-9\-]*)",
        ]),
        "subdivision_number": find([
            r"Sub[\-\s]?division\s*(?:No)?[:\-\s]+([A-Z0-9\-]+)",
        ]),
        "recorded_owner_name": find([
            r"(?:Recorded\s*Owner|Owner\s*Name|Patta\s*Holder|Name)[:\-\s]+([A-Za-z0-9\s\(\)\.]{3,60}?)(?:\n|,|Survey|Village|Extent|$)",
        ]),
        "village": find([
            r"Village[:\-\s]+([A-Za-z0-9\s\(\)\-]{2,45}?)(?:\n|,|Taluk|District|$)",
        ]),
        "taluk": find([
            r"Taluk[:\-\s]+([A-Za-z0-9\s\-]{2,45}?)(?:\n|,|District|$)",
        ]),
        "district": find([
            r"District[:\-\s]+([A-Za-z0-9\s\-]{2,45}?)(?:\n|,|Extent|$)",
        ]),
        "land_extent": find([
            r"(?:Land\s*)?Extent[:\-\s]+([0-9\.]+\s*(?:Acres|Acre|Hectares|Ha|Sq\.?m|Cents))",
        ]),
        "land_classification": find([
            r"(?:Land\s*)?Classification[:\-\s]+([A-Za-z\s]{3,35}?)(?:\n|,|Registration|$)",
        ]),
        "registration_date": find([
            r"(?:Registration|Issue|Dated)\s*(?:Date)?[:\-\s]+([0-9]{4}-[0-9]{2}-[0-9]{2}|[0-9]{2}[\/\-][0-9]{2}[\/\-][0-9]{4})",
        ]),
        "issuing_authority": find([
            r"(?:Issuing\s*Authority|Issued\s*By)[:\-\s]+([A-Za-z0-9\s,\(\)\-]{3,70}?)(?:\n|$)",
        ]),
    }


def _gemini_enrich_fields(text: str, base_fields: Dict[str, Optional[str]]) -> Dict[str, Any]:
    """Uses Gemini API structured JSON output when GEMINI_API_KEY is configured; falls back cleanly otherwise."""
    if not settings.GEMINI_API_KEY:
        base_fields["ai_summary"] = (
            "Extracted via rule-based OCR parser. Human verification by a Land Records Officer is mandatory before legal reliance."
        )
        return base_fields

    try:
        from google import genai
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        prompt = (
            "Extract structured land record fields from the OCR text below. "
            "Return ONLY valid JSON with keys: document_number, document_type, survey_number, "
            "subdivision_number, recorded_owner_name, village, taluk, district, land_extent, "
            "land_classification, registration_date, issuing_authority, ai_summary. "
            "Never invent missing facts; use null if absent.\n\nOCR TEXT:\n" + text[:4000]
        )
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )
        parsed = json.loads(response.text)
        for k, v in base_fields.items():
            if not parsed.get(k) and v:
                parsed[k] = v
        return parsed
    except Exception:
        base_fields["ai_summary"] = (
            "Extracted via deterministic OCR parser (Gemini enrichment unavailable). Officer verification required."
        )
        return base_fields


def extract_and_detect_inconsistencies(db: Session, doc: LandDocument) -> List[DocumentInconsistency]:
    """Runs field extraction, saves ExtractedDocumentField, and cross-checks against parcels & sibling documents."""
    raw_text = doc.raw_extracted_text or ""
    extracted_dict = _regex_extract(raw_text, doc.document_category)
    enriched = _gemini_enrich_fields(raw_text, extracted_dict)

    field_row = doc.extracted_fields
    if not field_row:
        field_row = ExtractedDocumentField(document_id=doc.id)
        db.add(field_row)

    for key in [
        "document_number", "document_type", "survey_number", "subdivision_number",
        "recorded_owner_name", "village", "taluk", "district", "land_extent",
        "land_classification", "registration_date", "issuing_authority", "ai_summary",
    ]:
        setattr(field_row, key, enriched.get(key))

    # Clear prior unresolved auto-detected issues for re-analysis
    db.query(DocumentInconsistency).filter(DocumentInconsistency.document_id == doc.id).delete()
    issues: List[DocumentInconsistency] = []

    def add_issue(issue_type: str, severity: str, desc: str):
        item = DocumentInconsistency(
            document_id=doc.id,
            project_id=doc.project_id,
            issue_type=issue_type,
            severity=severity,
            description=desc,
            is_resolved=False,
        )
        db.add(item)
        issues.append(item)

    # 1. Unreadable / Low OCR Confidence check
    if doc.ocr_confidence < 50.0 or len(raw_text.strip()) < 20:
        add_issue(
            "Unreadable document",
            "HIGH",
            f"OCR confidence is low ({doc.ocr_confidence}%). Rescan at 300 DPI or perform manual transcription.",
        )

    # 2. Mandatory fields check
    mandatory = ["survey_number", "recorded_owner_name", "village", "land_extent"]
    missing = [m for m in mandatory if not getattr(field_row, m)]
    if missing:
        add_issue(
            "Missing fields",
            "MEDIUM",
            f"Critical revenue fields could not be extracted: {', '.join(missing)}.",
        )

    # 3. Cross-check with linked Land Parcel
    if doc.parcel_id:
        parcel = db.query(LandParcel).filter(LandParcel.id == doc.parcel_id).first()
        if parcel:
            if field_row.survey_number and field_row.survey_number.lower() != parcel.survey_number.lower():
                add_issue(
                    "Survey number mismatch",
                    "HIGH",
                    f"Document survey '{field_row.survey_number}' does not match linked parcel survey '{parcel.survey_number}'.",
                )
            if parcel.recorded_owners and field_row.recorded_owner_name:
                recorded_names = [o.recorded_name.lower() for o in parcel.recorded_owners]
                if not any(field_row.recorded_owner_name.lower() in rn or rn in field_row.recorded_owner_name.lower() for rn in recorded_names):
                    add_issue(
                        "Recorded name difference",
                        "HIGH",
                        f"Extracted name '{field_row.recorded_owner_name}' differs from parcel register '{parcel.recorded_owners[0].recorded_name}'.",
                    )
            if field_row.land_extent:
                num_match = re.search(r"([0-9\.]+)", field_row.land_extent)
                if num_match:
                    doc_acres = float(num_match.group(1))
                    if abs(doc_acres - parcel.land_extent_acres) > 0.15:
                        add_issue(
                            "Inconsistent land extent",
                            "HIGH",
                            f"Document extent ({doc_acres} acres) differs from parcel GIS/revenue extent ({parcel.land_extent_acres} acres).",
                        )

    # 4. Check duplicate document number in same project
    if field_row.document_number:
        dup = (
            db.query(ExtractedDocumentField)
            .join(LandDocument)
            .filter(
                LandDocument.project_id == doc.project_id,
                LandDocument.id != doc.id,
                ExtractedDocumentField.document_number == field_row.document_number,
            )
            .first()
        )
        if dup:
            add_issue(
                "Duplicate record",
                "MEDIUM",
                f"Document number '{field_row.document_number}' already exists in another uploaded record for this project.",
            )

    if issues and doc.verification_status != "Verified":
        doc.verification_status = "Discrepancy Flagged"

    db.commit()
    return issues