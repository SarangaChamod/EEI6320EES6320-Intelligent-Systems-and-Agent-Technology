from typing import Annotated, Iterator

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.schemas.resource_allocation import (
    AllocationResponse,
    ConfirmAllocationRequest,
    ResourceCreate,
    ResourceResponse,
    ResourceUpdate,
)
from app.services.resource_allocation import confirm_allocations, recommend_allocation, release_allocation
from database.models import District, Incident, Resource, ResourceAllocation

router = APIRouter()


def session_for(request: Request) -> Iterator[Session]:
    yield from get_session(request.app.state.database_path)


DbSession = Annotated[Session, Depends(session_for)]


def resource_response(resource: Resource) -> ResourceResponse:
    return ResourceResponse(id=resource.id, name=resource.name, resource_type=resource.resource_type, district_id=resource.district_id, district_name=resource.district.name, total_quantity=resource.total_quantity, available_quantity=resource.available_quantity, allocated_quantity=resource.allocated_quantity, status=resource.status)


@router.get("/resources", response_model=list[ResourceResponse])
def list_resources(session: DbSession) -> list[ResourceResponse]:
    return [resource_response(item) for item in session.query(Resource).join(District).order_by(Resource.district_id, Resource.id).all()]


@router.post("/resources", response_model=ResourceResponse, status_code=status.HTTP_201_CREATED)
def create_resource(payload: ResourceCreate, session: DbSession) -> ResourceResponse:
    if session.get(District, payload.district_id) is None:
        raise HTTPException(status_code=422, detail="district_id does not reference an existing district")
    resource = Resource(**payload.model_dump())
    resource.resource_type = resource.resource_type.value if hasattr(resource.resource_type, "value") else resource.resource_type
    resource.status = "Available" if resource.available_quantity else "Depleted"
    session.add(resource)
    try:
        session.flush()
    except IntegrityError as exc:
        raise HTTPException(status_code=400, detail="Resource could not be saved") from exc
    return resource_response(resource)


@router.put("/resources/{resource_id}", response_model=ResourceResponse)
def update_resource(resource_id: int, payload: ResourceUpdate, session: DbSession) -> ResourceResponse:
    resource = session.get(Resource, resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="Resource not found")
    values = payload.model_dump(exclude_unset=True)
    if "district_id" in values and session.get(District, values["district_id"]) is None:
        raise HTTPException(status_code=422, detail="district_id does not reference an existing district")
    total = values.get("total_quantity", resource.total_quantity)
    available = values.get("available_quantity", resource.available_quantity)
    if available > total:
        raise HTTPException(status_code=422, detail="available_quantity cannot exceed total_quantity")
    if "resource_type" in values and hasattr(values["resource_type"], "value"):
        values["resource_type"] = values["resource_type"].value
    for key, value in values.items():
        setattr(resource, key, value)
    resource.status = "Available" if resource.available_quantity else "Depleted"
    session.flush()
    return resource_response(resource)


@router.get("/resource-allocation/recommendations/{incident_id}")
def allocation_recommendation(incident_id: int, session: DbSession):
    return recommend_allocation(session, incident_id)


@router.post("/resource-allocation/confirm", response_model=list[AllocationResponse], status_code=status.HTTP_201_CREATED)
def confirm_allocation(payload: ConfirmAllocationRequest, session: DbSession) -> list[AllocationResponse]:
    allocations = confirm_allocations(session, payload.incident_id, [(line.resource_id, line.quantity) for line in payload.allocations])
    incident = session.get(Incident, payload.incident_id)
    return [AllocationResponse(id=item.id, incident_id=item.incident_id, resource_id=item.resource_id, resource_type=item.resource.resource_type, source_district_id=item.resource.district_id, source_district=item.resource.district.name, destination_district_id=incident.district_id, destination_district=incident.district.name, quantity=item.quantity, allocation_status=item.allocation_status) for item in allocations]


@router.get("/resource-allocation/allocations/{incident_id}", response_model=list[AllocationResponse])
def list_confirmed_allocations(incident_id: int, session: DbSession) -> list[AllocationResponse]:
    incident = session.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    allocations = session.query(ResourceAllocation).filter(ResourceAllocation.incident_id == incident_id).order_by(ResourceAllocation.id).all()
    return [AllocationResponse(id=item.id, incident_id=item.incident_id, resource_id=item.resource_id, resource_type=item.resource.resource_type, source_district_id=item.resource.district_id, source_district=item.resource.district.name, destination_district_id=incident.district_id, destination_district=incident.district.name, quantity=item.quantity, allocation_status=item.allocation_status) for item in allocations]


@router.post("/resource-allocation/{allocation_id}/release", response_model=AllocationResponse)
def release_confirmed_allocation(allocation_id: int, session: DbSession) -> AllocationResponse:
    allocation = release_allocation(session, allocation_id)
    return AllocationResponse(id=allocation.id, incident_id=allocation.incident_id, resource_id=allocation.resource_id, resource_type=allocation.resource.resource_type, source_district_id=allocation.resource.district_id, source_district=allocation.resource.district.name, destination_district_id=allocation.incident.district_id, destination_district=allocation.incident.district.name, quantity=allocation.quantity, allocation_status=allocation.allocation_status)
