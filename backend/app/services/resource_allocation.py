from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from math import ceil

from fastapi import HTTPException
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.schemas.resource_allocation import (
    AllocationRecommendation,
    BackupRecommendation,
    ResourceOption,
    ResourceRequirement,
    ResourceType,
)
from app.services.risk_assessment import assess_incident
from database.models import BackupResourceRequest, District, Incident, Resource, ResourceAllocation


def resource_requirements(incident: Incident) -> dict[ResourceType, tuple[int, str]]:
    """Return transparent, deterministic academic simulation requirements."""
    affected = max(0, int(incident.affected_population or 0))
    medical = max(0, int(incident.medical_needs or 0))
    vulnerable = max(0, int(incident.vulnerable_people or 0))
    severity_factor = {"Critical": 1.5, "High": 1.25, "Medium": 1.0, "Low": 0.75}.get(incident.severity, 1.0)
    teams = max(1, ceil(affected / 250 * severity_factor))
    ambulances = max(1, ceil(medical / 5)) if medical or incident.severity in {"Critical", "High"} else 1
    boats = max(1, ceil(affected / 250 * severity_factor)) if incident.disaster_type == "Flood" else 0
    medical_units = max(1, ceil((medical + vulnerable / 2) / 20)) if medical or vulnerable else 0
    return {
        ResourceType.rescue_teams: (teams, f"{incident.severity} {incident.disaster_type} requires one rescue team per 250 affected people, scaled by severity ({teams})."),
        ResourceType.ambulances: (ambulances, f"Medical need count ({medical}) maps to one ambulance per five needs, with a severity minimum ({ambulances})."),
        ResourceType.boats: (boats, "Flood incidents require one boat per 250 affected people, scaled by severity." if boats else "Boats are not required because this is not a flood."),
        ResourceType.medical_units: (medical_units, f"Medical needs ({medical}) and vulnerable people ({vulnerable}) map to medical units using the transparent 20-person planning unit."),
    }


def _allocate_options(resources: list[Resource], quantity: int) -> list[ResourceOption]:
    remaining = quantity
    options: list[ResourceOption] = []
    for resource in sorted(resources, key=lambda item: item.id):
        recommended = min(remaining, resource.available_quantity)
        if recommended:
            options.append(ResourceOption(resource_id=resource.id, resource_name=resource.name, district_id=resource.district_id, district_name=resource.district.name, available_quantity=resource.available_quantity, recommended_quantity=recommended))
            remaining -= recommended
    return options


def recommend_allocation(session: Session, incident_id: int) -> AllocationRecommendation:
    incident = session.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    destination = session.get(District, incident.district_id)
    if destination is None:
        raise HTTPException(status_code=422, detail="Incident district does not exist")
    resources = list(session.query(Resource).join(District).order_by(Resource.id).all())
    by_type: dict[str, list[Resource]] = defaultdict(list)
    for resource in resources:
        by_type[resource.resource_type].append(resource)
    requirements: list[ResourceRequirement] = []
    for resource_type, (required, explanation) in resource_requirements(incident).items():
        local = [item for item in by_type[resource_type.value] if item.district_id == incident.district_id]
        local_available = sum(item.available_quantity for item in local)
        local_options = _allocate_options(local, required)
        remaining = max(0, required - sum(item.recommended_quantity for item in local_options))
        backups: list[BackupRecommendation] = []
        if remaining:
            for resource in sorted(by_type[resource_type.value], key=lambda item: (item.district_id, item.id)):
                if resource.district_id == incident.district_id or resource.available_quantity <= 0:
                    continue
                quantity = min(remaining, resource.available_quantity)
                backups.append(BackupRecommendation(resource_id=resource.id, resource_name=resource.name, source_district_id=resource.district_id, source_district=resource.district.name, quantity=quantity))
                remaining -= quantity
                if remaining == 0:
                    break
        requirements.append(ResourceRequirement(resource_type=resource_type, required_quantity=required, local_available_quantity=local_available, local_recommendations=local_options, backup_recommendations=backups, remaining_shortage=remaining, explanation=explanation))
    assessment = assess_incident(incident)
    return AllocationRecommendation(incident_id=incident.id, incident_title=incident.title, destination_district_id=destination.id, destination_district=destination.name, risk_score=assessment.risk_score, risk_level=assessment.risk_level.value, assessment_status=assessment.assessment_status.value, requirements=requirements)


def confirm_allocations(session: Session, incident_id: int, lines: list[tuple[int, int]]) -> list[ResourceAllocation]:
    if session.get(Incident, incident_id) is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    incident = session.get(Incident, incident_id)
    committed: list[ResourceAllocation] = []
    for resource_id, quantity in lines:
        resource = session.get(Resource, resource_id)
        if resource is None:
            raise HTTPException(status_code=404, detail=f"Resource {resource_id} not found")
        result = session.execute(update(Resource).where(Resource.id == resource_id, Resource.available_quantity >= quantity).values(available_quantity=Resource.available_quantity - quantity, status="Deployed").execution_options(synchronize_session="fetch"))
        if result.rowcount != 1:
            raise HTTPException(status_code=409, detail=f"Resource {resource.name} has insufficient available quantity")
        allocated_at = datetime.now(timezone.utc)
        allocation = ResourceAllocation(incident_id=incident_id, resource_id=resource_id, quantity=quantity, allocation_status="Allocated", allocated_at=allocated_at)
        session.add(allocation)
        if resource.district_id != incident.district_id:
            session.add(BackupResourceRequest(incident_id=incident_id, requesting_district_id=incident.district_id, providing_district_id=resource.district_id, resource_id=resource_id, requested_quantity=quantity, approved_quantity=quantity, request_status="Approved", requested_at=allocated_at, approved_at=allocated_at))
        committed.append(allocation)
    session.flush()
    return committed


def release_allocation(session: Session, allocation_id: int) -> ResourceAllocation:
    allocation = session.get(ResourceAllocation, allocation_id)
    if allocation is None:
        raise HTTPException(status_code=404, detail="Allocation not found")
    if allocation.allocation_status == "Released":
        raise HTTPException(status_code=409, detail="Allocation has already been released")
    result = session.execute(update(Resource).where(Resource.id == allocation.resource_id, Resource.available_quantity + allocation.quantity <= Resource.total_quantity).values(available_quantity=Resource.available_quantity + allocation.quantity, status="Available").execution_options(synchronize_session="fetch"))
    if result.rowcount != 1:
        raise HTTPException(status_code=409, detail="Resource quantity would exceed its total")
    allocation.allocation_status = "Released"
    session.flush()
    return allocation
