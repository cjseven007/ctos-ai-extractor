from pydantic import BaseModel, Field
from typing import List, Dict, Literal, Optional


DecisionBand = Literal["APPROVE", "APPROVE_WITH_CONDITIONS", "REVIEW", "REJECT"]


class ScoreBreakdown(BaseModel):
    financial_strength: float = 0
    banking_behaviour: float = 0
    legal_negative_events: float = 0
    governance: float = 0


class ScoringResult(BaseModel):
    score: float = Field(..., ge=0, le=100)
    band: DecisionBand
    credit_limit_rm: float = Field(..., ge=0)
    breakdown: ScoreBreakdown
    reasons: List[str] = Field(default_factory=list)

    # Useful debug values for explainability / QA
    features: Dict[str, Optional[float]] = Field(default_factory=dict)