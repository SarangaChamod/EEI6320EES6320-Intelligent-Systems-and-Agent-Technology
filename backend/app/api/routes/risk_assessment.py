from typing import Annotated, Iterator

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.schemas.risk_assessment import PrioritizedRiskAssessment, RiskAssessmentResponse
from app.services.risk_assessment import assess_incident_ai, prioritize_incidents
from database.models import Incident

router = APIRouter()


def session_for(request: Request) -> Iterator[Session]:
    yield from get_session(request.app.state.database_path)


DbSession = Annotated[Session, Depends(session_for)]


@router.get("/incidents", response_model=list[PrioritizedRiskAssessment])
def prioritized_incidents(session: DbSession) -> list[PrioritizedRiskAssessment]:
    return prioritize_incidents(session.query(Incident).all(), assessor=assess_incident_ai)


@router.get("/incidents/{incident_id}", response_model=RiskAssessmentResponse)
def assess_one(incident_id: int, session: DbSession) -> RiskAssessmentResponse:
    incident = session.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return assess_incident_ai(incident)
