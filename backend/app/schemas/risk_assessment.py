from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class RiskLevel(str, Enum):
    needs_information = "Needs Information"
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


class AssessmentSource(str, Enum):
    gemini = "gemini"
    fallback = "fallback"


class ResourceRecommendation(BaseModel):
    category: str = Field(min_length=1, max_length=100)
    quantity: int | None = Field(default=None, ge=0, le=2**63 - 1)
    urgency: str = Field(min_length=1, max_length=30)
    reason: str = Field(min_length=1, max_length=500)


class RiskAssessmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    incident_id: int
    risk_score: float = Field(ge=0, le=100)
    priority_score: float = Field(ge=0, le=100)
    risk_level: RiskLevel
    assessment_status: AssessmentStatus
    factors: list[RiskFactorContribution]
    limitations: list[str]
    priority_reason: str = ""
    impact_assessment: str = ""
    risk_factors: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    resource_recommendations: list[ResourceRecommendation] = Field(default_factory=list)
    assessment_confidence: float = Field(default=0, ge=0, le=1)
    assessment_source: AssessmentSource = AssessmentSource.fallback


class PrioritizedRiskAssessment(RiskAssessmentResponse):
    rank: int = Field(ge=1)
    title: str
    location: str
    disaster_type: str
