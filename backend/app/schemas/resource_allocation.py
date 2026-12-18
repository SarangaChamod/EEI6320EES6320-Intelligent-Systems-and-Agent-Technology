from enum import Enum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator


Quantity = Annotated[int, Field(strict=True, ge=0, le=2**63 - 1)]
PositiveQuantity = Annotated[int, Field(strict=True, gt=0, le=2**63 - 1)]


class ResourceType(str, Enum):
    rescue_teams = "Rescue Teams"
    ambulances = "Ambulances"
    boats = "Boats"
    medical_units = "Medical Units"


class ResourceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    resource_type: ResourceType
    district_id: Annotated[int, Field(strict=True, gt=0)]
    total_quantity: Quantity
    available_quantity: Quantity

    @model_validator(mode="after")
    def quantities_are_consistent(self) -> "ResourceCreate":
        if self.available_quantity > self.total_quantity:
            raise ValueError("available_quantity cannot exceed total_quantity")
        return self


class ResourceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    resource_type: ResourceType | None = None
    district_id: Annotated[int, Field(strict=True, gt=0)] | None = None
    total_quantity: Quantity | None = None
    available_quantity: Quantity | None = None


class ResourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    resource_type: ResourceType
    district_id: int
    district_name: str
    total_quantity: int
    available_quantity: int
    allocated_quantity: int
    status: str


class ResourceOption(BaseModel):
    resource_id: int
    resource_name: str
    district_id: int
    district_name: str
    available_quantity: int
    recommended_quantity: int


class BackupRecommendation(BaseModel):
    resource_id: int
    resource_name: str
    source_district_id: int
    source_district: str
    quantity: int


class ResourceRequirement(BaseModel):
    resource_type: ResourceType
    required_quantity: int
    local_available_quantity: int
    local_recommendations: list[ResourceOption]
    backup_recommendations: list[BackupRecommendation]
    remaining_shortage: int
    explanation: str
    already_allocated_quantity: int = 0
    higher_priority_incidents: list[str] = Field(default_factory=list)


class AllocationRecommendation(BaseModel):
    incident_id: int
    incident_title: str
    destination_district_id: int
    destination_district: str
    risk_score: float
    risk_level: str
    assessment_status: str
    assessment_source: str
    priority_rank: int | None
    decision_reason: str
    requirements: list[ResourceRequirement]
    recommendation_only: bool = True


class AllocationLine(BaseModel):
    resource_id: int
    quantity: PositiveQuantity


class ConfirmAllocationRequest(BaseModel):
    incident_id: Annotated[int, Field(strict=True, gt=0)]
    allocations: list[AllocationLine] = Field(min_length=1)

    @model_validator(mode="after")
    def reject_duplicate_resources(self) -> "ConfirmAllocationRequest":
        ids = [line.resource_id for line in self.allocations]
        if len(ids) != len(set(ids)):
            raise ValueError("Each resource may appear only once per confirmation")
        return self


class AllocationResponse(BaseModel):
    id: int
    incident_id: int
    resource_id: int
    resource_type: ResourceType
    source_district_id: int
    source_district: str
    destination_district_id: int
    destination_district: str
    quantity: int
    allocation_status: str
