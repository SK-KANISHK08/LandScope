from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import relationship
from app.core.database import Base

class RiskAssessment(Base):
    __tablename__ = "risk_assessments"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    scenario_id = Column(Integer, ForeignKey("route_scenarios.id", ondelete="SET NULL"), nullable=True)
    overall_risk_score = Column(Float, nullable=False)  # 0 to 100
    risk_category = Column(String(20), nullable=False)  # LOW, MEDIUM, HIGH
    model_methodology = Column(String(150), default="Rule-Based + Synthetic-Trained Gradient/RandomForest Classifier")
    explanation = Column(Text, nullable=False)
    suggested_verification_steps = Column(Text, nullable=True)  # JSON list
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    factors = relationship("RiskFactor", back_populates="assessment", cascade="all, delete-orphan")

class RiskFactor(Base):
    __tablename__ = "risk_factors"
    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("risk_assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    parcel_id = Column(Integer, ForeignKey("land_parcels.id", ondelete="SET NULL"), nullable=True)
    factor_name = Column(String(120), nullable=False)
    weight_contribution = Column(Float, default=0.0)
    severity = Column(String(20), default="MEDIUM")
    evidence_detail = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    assessment = relationship("RiskAssessment", back_populates="factors")

class SocialImpactAssessment(Base):
    __tablename__ = "social_impact_assessments"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    scenario_id = Column(Integer, ForeignKey("route_scenarios.id", ondelete="SET NULL"), nullable=True)
    affected_residential_parcels = Column(Integer, default=0)
    affected_agricultural_parcels = Column(Integer, default=0)
    estimated_affected_households = Column(Integer, default=0)
    livelihood_impact_level = Column(String(40), default="MODERATE")
    rehabilitation_zones = Column(Text, nullable=True)  # JSON list of villages/surveys needing SIA follow-up
    advisory_note = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())