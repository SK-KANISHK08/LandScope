from typing import Optional, List
from pydantic import BaseModel


class ExtractedFieldsSchema(BaseModel):
    document_number: Optional[str] = None
    document_type: Optional[str] = None
    survey_number: Optional[str] = None
    subdivision_number: Optional[str] = None
    recorded_owner_name: Optional[str] = None
    village: Optional[str] = None
    taluk: Optional[str] = None
    district: Optional[str] = None
    land_extent: Optional[str] = None
    land_classification: Optional[str] = None
    registration_date: Optional[str] = None
    issuing_authority: Optional[str] = None
    ai_summary: Optional[str] = None

    class Config:
        from_attributes = True


class InconsistencyOut(BaseModel):
    id: int
    issue_type: str
    severity: str
    description: str
    is_resolved: bool

    class Config:
        from_attributes = True


class VerificationRecordOut(BaseModel):
    id: int
    verified_by: int
    status: str
    officer_comments: Optional[str]
    created_at: str


class DocumentOut(BaseModel):
    id: int
    project_id: int
    parcel_id: Optional[int]
    document_category: str
    file_name: str
    file_type: str
    file_size_bytes: int
    raw_extracted_text: Optional[str]
    ocr_confidence: float
    verification_status: str
    is_demo_data: bool
    extracted_fields: Optional[ExtractedFieldsSchema] = None
    inconsistencies: List[InconsistencyOut] = []
    verifications: List[VerificationRecordOut] = []


class VerificationSubmit(BaseModel):
    status: str  # Verified, Discrepancy Flagged, Awaiting Verification, Unreadable
    officer_comments: Optional[str] = ""