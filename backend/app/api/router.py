from fastapi import APIRouter

from app.api.routes.health import router as health_router
from app.api.routes.incidents import router as incidents_router
from app.api.routes.districts import router as districts_router
from app.api.routes.monitoring import router as monitoring_router
from app.api.routes.risk_assessment import router as risk_assessment_router
from app.api.routes.resource_allocation import router as resource_allocation_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(incidents_router, prefix="/incidents", tags=["incidents"])
api_router.include_router(districts_router, prefix="/districts", tags=["districts"])
api_router.include_router(monitoring_router, prefix="/monitoring", tags=["disaster-monitoring"])
api_router.include_router(risk_assessment_router, prefix="/risk-assessment", tags=["risk-assessment"])
api_router.include_router(resource_allocation_router, tags=["resource-allocation"])
