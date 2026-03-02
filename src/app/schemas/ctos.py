from pydantic import BaseModel, Field
from typing import Optional, List


class CTOSScore(BaseModel):
    score_name: str = Field(..., description="Name of score metric, e.g. CTOS Score")
    value: Optional[float] = Field(None, description="Numeric score if available")
    grade: Optional[str] = Field(None, description="Grade/band if present")
    raw_text: Optional[str] = Field(None, description="Original text snippet (optional)")


class CompanyIdentity(BaseModel):
    company_name: str = Field(..., description="Registered company name")
    ssm_number: Optional[str] = Field(None, description="SSM / Registration number")
    old_registration_number: Optional[str] = Field(None, description="Old ROC/ROB number if present")
    company_status: Optional[str] = Field(None, description="e.g. Active, Winding up, etc.")


class CTOSExtraction(BaseModel):
    identity: CompanyIdentity
    report_date: Optional[str] = Field(None, description="Report generated date if present")
    scores: List[CTOSScore] = Field(default_factory=list)
    notes: Optional[str] = Field(None, description="Any important qualifiers/remarks")