from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import relationship
from app.core.database import Base

class LandParcel(Base):
    __tablename__ = "land_parcels"
    id = Column(Integer, primary_key=True, index=True)
    parcel_code = Column(String(60), unique=True, nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    survey_number = Column(String(60), nullable=False, index=True)
    subdivision_number = Column(String(40), nullable=True)
    village = Column(String(120), nullable=False, index=True)
    taluk = Column(String(120), nullable=False)
    district = Column(String(120), nullable=False)
    land_classification = Column(String(80), nullable=False)  # Residential, Agricultural, Wet Land, Dry Land, Government Poramboke, Forest
    land_extent_acres = Column(Float, nullable=False)
    land_extent_sqm = Column(Float, nullable=False)
    guidance_value_per_acre_inr = Column(Float, default=2500000.0)
    document_status = Column(String(50), default="Pending Verification")
    risk_category = Column(String(20), default="MEDIUM", index=True)  # LOW, MEDIUM, HIGH
    geometry_geojson = Column(Text, nullable=False)  # GeoJSON Polygon string (migrates cleanly to PostGIS Geometry)
    centroid_lat = Column(Float, nullable=True)
    centroid_lng = Column(Float, nullable=True)
    is_demo_data = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    recorded_owners = relationship("LandOwnerAsRecorded", back_populates="parcel", cascade="all, delete-orphan")

class LandOwnerAsRecorded(Base):
    __tablename__ = "land_owners_as_recorded"
    id = Column(Integer, primary_key=True, index=True)
    parcel_id = Column(Integer, ForeignKey("land_parcels.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_name = Column(String(180), nullable=False)
    relationship_detail = Column(String(120), nullable=True)
    share_percentage = Column(Float, default=100.0)
    source_record_type = Column(String(80), nullable=True)
    is_demo_data = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    parcel = relationship("LandParcel", back_populates="recorded_owners")

class ParcelRelationship(Base):
    __tablename__ = "parcel_relationships"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    source_node_type = Column(String(50), nullable=False)  # parcel, document, owner, project, observation
    source_node_id = Column(String(80), nullable=False)
    target_node_type = Column(String(50), nullable=False)
    target_node_id = Column(String(80), nullable=False)
    relationship_type = Column(String(80), nullable=False)  # RECORDED_IN, CLAIMED_BY, MISMATCH_WITH, AFFECTED_BY
    has_conflict = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())