from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import relationship
from app.core.database import Base

class ProposedRoute(Base):
    __tablename__ = "proposed_routes"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    route_name = Column(String(120), nullable=False)
    routing_source = Column(String(80), default="OSRM Road Network")
    distance_type = Column(String(80), default="Calculated Road Distance")
    distance_km = Column(Float, nullable=False)
    duration_minutes = Column(Float, default=0.0)
    corridor_width_m = Column(Float, default=45.0)
    route_geojson = Column(Text, nullable=False)
    corridor_buffer_geojson = Column(Text, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class RouteScenario(Base):
    __tablename__ = "route_scenarios"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    route_id = Column(Integer, ForeignKey("proposed_routes.id", ondelete="CASCADE"), nullable=False)
    scenario_code = Column(String(40), nullable=False)  # Scenario A, Scenario B, Scenario C
    scenario_title = Column(String(150), nullable=False)
    corridor_width_m = Column(Float, default=45.0)
    route_length_km = Column(Float, default=0.0)
    affected_parcel_count = Column(Integer, default=0)
    affected_area_ha = Column(Float, default=0.0)
    residential_parcel_count = Column(Integer, default=0)
    agricultural_parcel_count = Column(Integer, default=0)
    other_parcel_count = Column(Integer, default=0)
    environmental_overlap_count = Column(Integer, default=0)
    document_risk_count = Column(Integer, default=0)
    estimated_acquisition_cost_cr = Column(Float, default=0.0)
    overall_score = Column(Float, default=0.0)
    score_explanation = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    route = relationship("ProposedRoute")
    affected_parcels = relationship("AffectedParcel", back_populates="scenario", cascade="all, delete-orphan")

class AffectedParcel(Base):
    __tablename__ = "affected_parcels"
    id = Column(Integer, primary_key=True, index=True)
    scenario_id = Column(Integer, ForeignKey("route_scenarios.id", ondelete="CASCADE"), nullable=False, index=True)
    parcel_id = Column(Integer, ForeignKey("land_parcels.id", ondelete="CASCADE"), nullable=False, index=True)
    intersection_area_sqm = Column(Float, nullable=False)
    intersection_percentage = Column(Float, default=0.0)
    estimated_compensation_inr = Column(Float, default=0.0)
    impact_severity = Column(String(30), default="MEDIUM")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    scenario = relationship("RouteScenario", back_populates="affected_parcels")
    parcel = relationship("LandParcel")

class EnvironmentalFeature(Base):
    __tablename__ = "environmental_features"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    feature_name = Column(String(160), nullable=False)
    feature_category = Column(String(80), nullable=False)  # River, Lake, Water body, Forest, Protected area, Sensitive ecological zone
    severity = Column(String(30), default="HIGH")
    source_dataset = Column(String(150), default="DEMO GIS Overlay Layer")
    required_review = Column(String(200), nullable=True)
    geometry_geojson = Column(Text, nullable=False)
    is_demo_data = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())