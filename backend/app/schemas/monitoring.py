from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class MonitoringSource(str, Enum):
    gemini = "gemini"
    fallback = "fallback"


class DisasterExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    disaster_type: str | None = Field(default=None, max_length=50)
    location: str | None = Field(default=None, max_length=255)
    district: str | None = Field(default=None, max_length=100)
    affected_population: int | None = Field(default=None, ge=0, le=2**63 - 1)
    severity_indicators: list[str] = Field(default_factory=list, max_length=20)
    medical_needs: int | None = Field(default=None, ge=0, le=2**63 - 1)
    vulnerable_people: int | None = Field(default=None, ge=0, le=2**63 - 1)
    observations: list[str] = Field(default_factory=list, max_length=30)
    assumptions: list[str] = Field(default_factory=list, max_length=20)


class MonitoringRequest(BaseModel):
    report: str = Field(min_length=1, max_length=10000)


class MonitoringResponse(BaseModel):
    original_report: str = Field(min_length=1, max_length=10000)
    extraction: DisasterExtraction
    source: MonitoringSource
    message: str
