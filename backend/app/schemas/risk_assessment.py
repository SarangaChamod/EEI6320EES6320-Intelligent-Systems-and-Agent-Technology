from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class RiskLevel(str, Enum):
    critical = "Critical"
    high = "High"
    medium = "Medium"
    low = "Low"


class AssessmentStatus(str, Enum):
    complete = "Complete"
    incomplete = "Needs information"


class RiskFactorContribution(BaseModel):
    name: str
    value: str | int | float | None
    points: float = Field(ge=0)
    max_points: float = Field(gt=0)
    explanation: str
    available: bool


class RiskAssessmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    incident_id: int
    risk_score: float = Field(ge=0, le=100)
    risk_level: RiskLevel
    assessment_status: AssessmentStatus
    factors: list[RiskFactorContribution]
    limitations: list[str]


class PrioritizedRiskAssessment(RiskAssessmentResponse):
    rank: int = Field(ge=1)
    title: str
    location: str
    disaster_type: str
