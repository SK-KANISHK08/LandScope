import os
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.core.permissions import get_current_user, require_roles, ROLE_ADMIN, ROLE_LAND_OFFICER, ROLE_PLANNER
from app.core.audit import log_audit
from app.models.user_models import User
from app.models.project_models import Project
from app.models.document_models import LandDocument, DocumentVerification
from app.schemas.document_schema import (
    DocumentOut, ExtractedFieldsSchema, InconsistencyOut, VerificationRecordOut, VerificationSubmit
)
from app.ai.ocr_processor import validate_file, extract_document_text
from app.ai.field_extractor import extract_and_detect_inconsistencies

router = APIRouter(prefix="/documents", tags=["Document Investigation & OCR"])


def _serialize_doc(doc: LandDocument) -> DocumentOut:
    ef = ExtractedFieldsSchema.model_validate(doc.extracted_fields) if doc.extracted_fields else None
    issues = [InconsistencyOut.model_validate(i) for i in doc.inconsistencies]
    verifs = [
        VerificationRecordOut(
            id=v.id,
            verified_by=v.verified_by,
            status=v.status,
            officer_comments=v.officer_comments,
            created_at=str(v.created_at),
        )
        for v in doc.verifications
    ]
    return DocumentOut(
        id=doc.id,
        project_id=doc.project_id,
        parcel_id=doc.parcel_id,
        document_category=doc.document_category,
        file_name=doc.file_name,
        file_type=doc.file_type,
        file_size_bytes=doc.file_size_bytes,
        raw_extracted_text=doc.raw_extracted_text,
        ocr_confidence=doc.ocr_confidence,
        verification_status=doc.verification_status,
        is_demo_data=doc.is_demo_data,
        extracted_fields=ef,
        inconsistencies=issues,
        verifications=verifs,
    )


@router.post("/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    project_id: int = Form(...),
    document_category: str = Form(...),
    parcel_id: Optional[int] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_LAND_OFFICER, ROLE_PLANNER])),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Selected project not found")

    content = await file.read()
    try:
        file_type = validate_file(file.filename or "document.pdf", len(content))
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))

    safe_name = f"{uuid.uuid4().hex}_{os.path.basename(file.filename or 'upload')}"
    dest_path = os.path.join(settings.UPLOAD_DIR, safe_name)
    with open(dest_path, "wb") as f:
        f.write(content)

    raw_text, ocr_conf = extract_document_text(dest_path, file_type)

    doc = LandDocument(
        project_id=project_id,
        parcel_id=parcel_id,
        document_category=document_category,
        file_name=file.filename or safe_name,
        stored_file_path=dest_path,
        file_type=file_type,
        file_size_bytes=len(content),
        raw_extracted_text=raw_text,
        ocr_confidence=ocr_conf,
        verification_status="Awaiting Verification",
        uploaded_by=current_user.id,
        is_demo_data=False,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    extract_and_detect_inconsistencies(db, doc)
    db.refresh(doc)
    log_audit(db, current_user.id, "DOCUMENT_UPLOADED", "land_documents", doc.id, {"file": doc.file_name})
    return _serialize_doc(doc)


@router.get("", response_model=List[DocumentOut])
def list_documents(
    project_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(LandDocument)
    if project_id:
        q = q.filter(LandDocument.project_id == project_id)
    docs = q.order_by(LandDocument.created_at.desc()).all()
    return [_serialize_doc(d) for d in docs]


@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(
    doc_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    doc = db.query(LandDocument).filter(LandDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return _serialize_doc(doc)


@router.post("/{doc_id}/analyse", response_model=DocumentOut)
def reanalyse_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_LAND_OFFICER])),
):
    doc = db.query(LandDocument).filter(LandDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if os.path.exists(doc.stored_file_path):
        raw_text, ocr_conf = extract_document_text(doc.stored_file_path, doc.file_type)
        doc.raw_extracted_text = raw_text
        doc.ocr_confidence = ocr_conf
    extract_and_detect_inconsistencies(db, doc)
    db.refresh(doc)
    log_audit(db, current_user.id, "DOCUMENT_REANALYSED", "land_documents", doc.id)
    return _serialize_doc(doc)


@router.put("/{doc_id}/fields", response_model=DocumentOut)
def update_extracted_fields(
    doc_id: int,
    payload: ExtractedFieldsSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_LAND_OFFICER])),
):
    doc = db.query(LandDocument).filter(LandDocument.id == doc_id).first()
    if not doc or not doc.extracted_fields:
        raise HTTPException(status_code=404, detail="Document or extracted fields not found")

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(doc.extracted_fields, k, v)
    db.commit()
    db.refresh(doc)
    log_audit(db, current_user.id, "DOCUMENT_FIELDS_CORRECTED", "land_documents", doc.id)
    return _serialize_doc(doc)


@router.post("/{doc_id}/verify", response_model=DocumentOut)
def verify_document(
    doc_id: int,
    payload: VerificationSubmit,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([ROLE_ADMIN, ROLE_LAND_OFFICER])),
):
    doc = db.query(LandDocument).filter(LandDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    doc.verification_status = payload.status
    if payload.status == "Verified":
        for issue in doc.inconsistencies:
            issue.is_resolved = True

    verif = DocumentVerification(
        document_id=doc.id,
        verified_by=current_user.id,
        status=payload.status,
        officer_comments=payload.officer_comments,
    )
    db.add(verif)
    db.commit()
    db.refresh(doc)
    log_audit(db, current_user.id, "DOCUMENT_VERIFIED", "land_documents", doc.id, {"status": payload.status})
    return _serialize_doc(doc)


@router.get("/{doc_id}/download")
def download_document(
    doc_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    doc = db.query(LandDocument).filter(LandDocument.id == doc_id).first()
    if not doc or not os.path.exists(doc.stored_file_path):
        raise HTTPException(status_code=404, detail="Document file not available on disk")
    return FileResponse(path=doc.stored_file_path, filename=doc.file_name)