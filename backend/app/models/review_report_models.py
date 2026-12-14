from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import relationship
from app.core.database import Base

class DepartmentReview(Base):
    __tablename__ = "department_reviews"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False, index=True)
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    review_status = Column(String(60), default="Not Started", index=True)  # Not Started, Under Review, Clarification Required, Observation Submitted, Approved for Further Review
    checklist_progress = Column(Text, nullable=True)  # JSON dict
    risk_observations = Column(Text, nullable=True)
    recommendations = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    department = relationship("Department")
    comments = relationship("DepartmentComment", back_populates="review", cascade="all, delete-orphan")

class DepartmentComment(Base):
    __tablename__ = "department_comments"
    id = Column(Integer, primary_key=True, index=True)
    review_id = Column(Integer, ForeignKey("department_reviews.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    comment_type = Column(String(50), default="Observation")  # Observation, Clarification Request, Response
    comment_text = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    review = relationship("DepartmentReview", back_populates="comments")
    author = relationship("User")

class Recommendation(Base):
    __tablename__ = "recommendations"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    recommended_scenario_code = Column(String(40), nullable=True)
    executive_summary = Column(Text, nullable=False)
    supporting_evidence = Column(Text, nullable=False)  # JSON list
    advantages = Column(Text, nullable=True)  # JSON list
    disadvantages = Column(Text, nullable=True)  # JSON list
    unresolved_risks = Column(Text, nullable=True)  # JSON list
    missing_information = Column(Text, nullable=True)  # JSON list
    suggested_next_steps = Column(Text, nullable=True)  # JSON list
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class GeneratedReport(Base):
    __tablename__ = "generated_reports"
    id = Column(Integer, primary_key=True, index=True)
    report_code = Column(String(60), unique=True, nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    report_type = Column(String(100), nullable=False)
    file_path = Column(String(500), nullable=False)
    generated_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())