from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import relationship
from app.core.database import Base

class Project(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True, index=True)
    project_code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False, index=True)
    category = Column(String(100), nullable=False)  # National highways, State highways, Railway corridors, etc.
    description = Column(Text, nullable=True)
    responsible_department = Column(String(150), nullable=False)
    infrastructure_type = Column(String(100), nullable=False)
    corridor_width_m = Column(Float, default=45.0)
    estimated_length_km = Column(Float, default=0.0)
    required_land_area_ha = Column(Float, default=0.0)
    priority = Column(String(40), default="High")  # Low, Medium, High, Critical
    estimated_budget_cr = Column(Float, default=0.0)
    start_date = Column(String(30), nullable=True)
    expected_completion_date = Column(String(30), nullable=True)
    status = Column(String(50), default="Under Analysis", index=True)
    is_demo_data = Column(Boolean, default=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    assigned_user_ids = Column(Text, default="[]")  # JSON list of assigned user IDs
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    locations = relationship("ProjectLocation", back_populates="project", cascade="all, delete-orphan")

class ProjectLocation(Base):
    __tablename__ = "project_locations"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    start_location_name = Column(String(255), nullable=False)
    destination_location_name = Column(String(255), nullable=False)
    start_lat = Column(Float, nullable=False)
    start_lng = Column(Float, nullable=False)
    dest_lat = Column(Float, nullable=False)
    dest_lng = Column(Float, nullable=False)
    resolved_start_display = Column(String(300), nullable=True)
    resolved_dest_display = Column(String(300), nullable=True)
    bbox_geojson = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project", back_populates="locations")