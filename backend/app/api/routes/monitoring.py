from fastapi import APIRouter

from app.schemas.monitoring import MonitoringRequest, MonitoringResponse
from app.services.monitoring import analyze_report

router = APIRouter()


@router.post("/analyze", response_model=MonitoringResponse)
def analyze(payload: MonitoringRequest) -> MonitoringResponse:
    return analyze_report(payload.report)
