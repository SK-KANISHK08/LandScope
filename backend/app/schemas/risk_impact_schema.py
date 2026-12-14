from typing import Optional
from pydantic import BaseModel


class RiskAnalyseRequest(BaseModel):
    project_id: int
    scenario_id: Optional[int] = None