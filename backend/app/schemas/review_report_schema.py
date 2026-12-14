from typing import Optional, Dict, Any
from pydantic import BaseModel


class DepartmentReviewCreate(BaseModel):
    project_id: int
    department_id: int


class DepartmentReviewUpdate(BaseModel):
    review_status: str  # Not Started, Under Review, Clarification Required, Observation Submitted, Approved for Further Review
    checklist_progress: Optional[Dict[str, bool]] = None
    risk_observations: Optional[str] = None
    recommendations: Optional[str] = None


class DepartmentCommentCreate(BaseModel):
    comment_type: str = "Observation"
    comment_text: str


class ReportGenerateRequest(BaseModel):
    project_id: int
    report_type: str = "Final decision-support report"