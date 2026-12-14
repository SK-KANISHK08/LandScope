from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import relationship
from app.core.database import Base

class LandDocument(Base):
    __tablename__ = "land_documents"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    parcel_id = Column(Integer, ForeignKey("land_parcels.id", ondelete="SET NULL"), nullable=True, index=True)
    document_category = Column(String(80), nullable=False)  # Patta, Chitta, Adangal, Survey records, Sale deeds, etc.
    file_name = Column(String(255), nullable=False)
    stored_file_path = Column(String(500), nullable=False)
    file_type = Column(String(20), nullable=False)
    file_size_bytes = Column(Integer, default=0)
    raw_extracted_text = Column(Text, nullable=True)
    ocr_confidence = Column(Float, default=0.0)
    verification_status = Column(String(50), default="Awaiting Verification", index=True)  # Awaiting Verification, Verified, Discrepancy Flagged, Unreadable
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    is_demo_data = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    extracted_fields = relationship("ExtractedDocumentField", back_populates="document", uselist=False, cascade="all, delete-orphan")
    verifications = relationship("DocumentVerification", back_populates="document", cascade="all, delete-orphan")
    inconsistencies = relationship("DocumentInconsistency", back_populates="document", cascade="all, delete-orphan")

class ExtractedDocumentField(Base):
    __tablename__ = "extracted_document_fields"
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("land_documents.id", ondelete="CASCADE"), unique=True, nullable=False)
    document_number = Column(String(100), nullable=True)
    document_type = Column(String(80), nullable=True)
    survey_number = Column(String(60), nullable=True, index=True)
    subdivision_number = Column(String(40), nullable=True)
    recorded_owner_name = Column(String(180), nullable=True)
    village = Column(String(120), nullable=True)
    taluk = Column(String(120), nullable=True)
    district = Column(String(120), nullable=True)
    land_extent = Column(String(80), nullable=True)
    land_classification = Column(String(80), nullable=True)
    registration_date = Column(String(50), nullable=True)
    issuing_authority = Column(String(180), nullable=True)
    ai_summary = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    document = relationship("LandDocument", back_populates="extracted_fields")

class DocumentVerification(Base):
    __tablename__ = "document_verifications"
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("land_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    verified_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(String(50), nullable=False)
    officer_comments = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    document = relationship("LandDocument", back_populates="verifications")

class DocumentInconsistency(Base):
    __tablename__ = "document_inconsistencies"
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("land_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    issue_type = Column(String(100), nullable=False)  # Survey number mismatch, Recorded name difference, Missing fields, etc.
    severity = Column(String(30), default="MEDIUM")  # LOW, MEDIUM, HIGH
    description = Column(Text, nullable=False)
    is_resolved = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    document = relationship("LandDocument", back_populates="inconsistencies")