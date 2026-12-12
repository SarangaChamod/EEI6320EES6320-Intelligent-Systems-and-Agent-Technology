from datetime import datetime, timezone
from enum import Enum
from typing import Annotated, Iterator

from fastapi import APIRouter, Depends, HTTPException, Path, Request, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.database import get_session
from database.models import District, Incident

router = APIRouter()
SQLITE_INTEGER_MAX = 2**63 - 1
Counter = Annotated[int, Field(strict=True, ge=0, le=SQLITE_INTEGER_MAX)]
DistrictId = Annotated[int, Field(strict=True, gt=0, le=SQLITE_INTEGER_MAX)]
IncidentId = Annotated[int, Path(ge=-SQLITE_INTEGER_MAX, le=SQLITE_INTEGER_MAX)]


class DisasterType(str, Enum):
    flood = "Flood"
    landslide = "Landslide"
    storm = "Storm"
    other = "Other"


class Severity(str, Enum):
    critical = "Critical"
    high = "High"
    medium = "Medium"
    low = "Low"


class IncidentStatus(str, Enum):
    open = "Open"
    assessing = "Assessing"
    responding = "Responding"
    resolved = "Resolved"


class IncidentInput(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    disaster_type: DisasterType
    district_id: DistrictId
    location: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=10000)
    affected_population: Counter
    severity: Severity
    medical_needs: Counter = 0
    vulnerable_people: Counter = 0
    status: IncidentStatus = IncidentStatus.open

    @field_validator("location", mode="before")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value


class IncidentUpdate(BaseModel):
    """PUT accepts supplied fields only; omission preserves existing values."""
    title: str | None = Field(default=None, max_length=200)
    disaster_type: DisasterType | None = None
    district_id: DistrictId | None = None
    location: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=10000)
    affected_population: Counter | None = None
    severity: Severity | None = None
    medical_needs: Counter | None = None
    vulnerable_people: Counter | None = None
    status: IncidentStatus | None = None

    @field_validator("location", mode="before")
    @classmethod
    def trim_location(cls, value: str | None) -> str | None:
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def reject_null_required_fields(self) -> "IncidentUpdate":
        for name in self.model_fields_set - {"title", "description"}:
            if getattr(self, name) is None:
                raise ValueError(f"{name} must not be null")
        return self


class IncidentResponse(BaseModel):
    # Read legacy records without forcing an edit or rewriting old text values.
    # Input-only enum/length policies must not make pre-existing data unreadable.
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    disaster_type: str
    district_id: int
    location: str
    description: str | None
    affected_population: int
    severity: str
    medical_needs: int
    vulnerable_people: int
    status: str
    risk_score: float
    priority_level: str
    reported_at: datetime
    created_at: datetime
    updated_at: datetime

    @field_validator("reported_at", "created_at", "updated_at")
    @classmethod
    def explicit_utc(cls, value: datetime) -> datetime:
        # SQLite CURRENT_TIMESTAMP and historic naive values are stored as UTC.
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def session_for(request: Request) -> Iterator[Session]:
    yield from get_session(request.app.state.database_path)


DbSession = Annotated[Session, Depends(session_for)]


def priority_for(severity: Severity, affected: int, medical: int, vulnerable: int) -> tuple[float, str]:
    score = 15 + {Severity.critical: 40, Severity.high: 28, Severity.medium: 16, Severity.low: 5}.get(severity, 0)
    score += min(18, (affected // 100) * 2) + min(12, medical * 2) + min(10, (vulnerable // 20) * 2)
    score = min(100, score)
    return float(score), "Critical" if score >= 80 else "High" if score >= 60 else "Medium" if score >= 40 else "Low"


def save_incident(session: Session, payload: IncidentInput | IncidentUpdate, incident: Incident | None = None) -> Incident:
    if incident is None:
        values = payload.model_dump()
    else:
        values = {name: getattr(incident, name) for name in IncidentInput.model_fields}
        values.update(payload.model_dump(exclude_unset=True))
    if session.get(District, values["district_id"]) is None:
        raise HTTPException(status_code=422, detail="district_id does not reference an existing district")
    score, priority = priority_for(values["severity"], values["affected_population"], values["medical_needs"], values["vulnerable_people"])
    kind = values["disaster_type"]
    kind = kind.value if isinstance(kind, Enum) else kind
    values["title"] = values["title"] or f"{kind} incident at {values['location']}"[:200]
    values.update(risk_score=score, priority_level=priority)
    if incident is None:
        incident = Incident(**values, reported_at=datetime.now(timezone.utc))
        session.add(incident)
    else:
        for key, value in values.items():
            setattr(incident, key, value)
        incident.updated_at = datetime.now(timezone.utc)
    session.flush()
    return incident


@router.post("", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
def create_incident(payload: IncidentInput, session: DbSession) -> Incident:
    try:
        return save_incident(session, payload)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=400, detail="Incident could not be saved") from exc


@router.get("", response_model=list[IncidentResponse])
def list_incidents(session: DbSession) -> list[Incident]:
    return list(session.query(Incident).order_by(Incident.created_at.desc(), Incident.id.desc()).all())


def find_incident(incident_id: int, session: Session) -> Incident:
    incident = session.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident


@router.get("/{incident_id}", response_model=IncidentResponse)
def get_incident(incident_id: IncidentId, session: DbSession) -> Incident:
    return find_incident(incident_id, session)


@router.put("/{incident_id}", response_model=IncidentResponse)
def update_incident(incident_id: IncidentId, payload: IncidentUpdate, session: DbSession) -> Incident:
    incident = find_incident(incident_id, session)
    try:
        return save_incident(session, payload, incident)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=400, detail="Incident could not be updated") from exc


@router.delete("/{incident_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_incident(incident_id: IncidentId, session: DbSession) -> None:
    incident = find_incident(incident_id, session)
    try:
        session.delete(incident)
        session.flush()
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=409, detail="Incident cannot be deleted while related records exist") from exc
