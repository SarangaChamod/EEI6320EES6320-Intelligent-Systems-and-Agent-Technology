from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from math import ceil

from fastapi import HTTPException
from sqlalchemy import select, text, update
from sqlalchemy.orm import Session, joinedload

from app.schemas.resource_allocation import (
    AllocationRecommendation,
    BackupRecommendation,
    ResourceOption,
    ResourceRequirement,
    ResourceType,
)
from app.schemas.risk_assessment import AssessmentStatus, PrioritizedRiskAssessment
from app.services.risk_assessment import rank_assessed_incidents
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


def _plan_requirements(
    incident: Incident,
    resources: dict[str, list[Resource]],
    remaining_stock: dict[int, int],
    assigned: dict[tuple[int, str], int],
    earlier_requests: dict[str, list[str]],
) -> list[ResourceRequirement]:
    requirements = []
    for resource_type, (required, explanation) in resource_requirements(incident).items():
        committed = assigned.get((incident.id, resource_type.value), 0)
        unmet = max(0, required - committed)
        candidates = resources[resource_type.value]
        local_available = sum(remaining_stock[item.id] for item in candidates if item.district_id == incident.district_id)
        local_options: list[ResourceOption] = []
        backups: list[BackupRecommendation] = []
        for resource in sorted(candidates, key=lambda item: (item.district_id != incident.district_id, item.district_id, item.id)):
            if unmet == 0:
                break
            available = remaining_stock[resource.id]
            quantity = min(unmet, available)
            if not quantity:
                continue
            if resource.district_id == incident.district_id:
                local_options.append(ResourceOption(
                    resource_id=resource.id, resource_name=resource.name, district_id=resource.district_id,
                    district_name=resource.district.name, available_quantity=available,
                    recommended_quantity=quantity,
                ))
            else:
                backups.append(BackupRecommendation(
                    resource_id=resource.id, resource_name=resource.name, source_district_id=resource.district_id,
                    source_district=resource.district.name, quantity=quantity,
                ))
            remaining_stock[resource.id] -= quantity
            unmet -= quantity
        requirements.append(ResourceRequirement(
            resource_type=resource_type, required_quantity=required, local_available_quantity=local_available,
            local_recommendations=local_options, backup_recommendations=backups, remaining_shortage=unmet,
            explanation=explanation, already_allocated_quantity=committed,
            higher_priority_incidents=list(earlier_requests[resource_type.value]) if unmet else [],
        ))
    return requirements


def _plan_ranked_allocation(
    session: Session,
    incident: Incident,
    incidents: dict[int, Incident],
    ranking: list[PrioritizedRiskAssessment],
) -> AllocationRecommendation:
    destination = session.get(District, incident.district_id)
    if destination is None:
        raise HTTPException(status_code=422, detail="Incident district does not exist")
    assessment = next(item for item in ranking if item.incident_id == incident.id)
    eligible = [
        item for item in ranking
        if item.assessment_status == AssessmentStatus.complete and incidents[item.incident_id].status != "Resolved"
    ]
    priority_rank = None
    requirements: list[ResourceRequirement] = []
    if incident.status == "Resolved":
        reason = "Agent 3 skips resolved incidents."
    elif assessment.assessment_status != AssessmentStatus.complete:
        reason = "Agent 2 marked this incident as needing information. Review the assessment before allocating resources."
    else:
        resources: dict[str, list[Resource]] = defaultdict(list)
        remaining_stock: dict[int, int] = {}
        for item in session.query(Resource).options(joinedload(Resource.district)).all():
            resources[item.resource_type].append(item)
            remaining_stock[item.id] = item.available_quantity
        assigned: dict[tuple[int, str], int] = defaultdict(int)
        for row, resource_type in (
            session.query(ResourceAllocation, Resource.resource_type)
            .join(Resource, ResourceAllocation.resource_id == Resource.id)
            .filter(ResourceAllocation.allocation_status.in_(("Allocated", "Dispatched")))
        ):
            assigned[row.incident_id, resource_type] += row.quantity
        earlier_requests: dict[str, list[str]] = defaultdict(list)
        for rank, ranked in enumerate(eligible, start=1):
            candidate = incidents[ranked.incident_id]
            requirements = _plan_requirements(candidate, resources, remaining_stock, assigned, earlier_requests)
            if candidate.id == incident.id:
                priority_rank = rank
                break
            for requirement in requirements:
                quantity = sum(item.recommended_quantity for item in requirement.local_recommendations)
                quantity += sum(item.quantity for item in requirement.backup_recommendations)
                if quantity:
                    earlier_requests[requirement.resource_type.value].append(f"#{rank} {candidate.title} ({quantity})")
        reason = (
            f"Agent 2 ranked this incident #{priority_rank} among {len(eligible)} eligible incidents. "
            "Agent 3 plans for higher-priority incidents first, then uses the remaining stock for this incident."
        )
    return AllocationRecommendation(
        incident_id=incident.id, incident_title=incident.title, destination_district_id=destination.id,
        destination_district=destination.name, risk_score=assessment.risk_score, risk_level=assessment.risk_level.value,
        assessment_status=assessment.assessment_status.value, assessment_source=assessment.assessment_source.value,
        priority_rank=priority_rank, decision_reason=reason, requirements=requirements,
    )


def recommend_allocation(session: Session, incident_id: int) -> AllocationRecommendation:
    incidents = {item.id: item for item in session.query(Incident).options(joinedload(Incident.district)).all()}
    incident = incidents.get(incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return _plan_ranked_allocation(session, incident, incidents, rank_assessed_incidents(incidents.values()))


def confirm_allocations(session: Session, incident_id: int, lines: list[tuple[int, int]]) -> list[ResourceAllocation]:
    # Assess outside the SQLite write lock: Gemini can involve a network request.
    incident_rows = select(Incident.__table__).order_by(Incident.id)
    assessed_rows = session.execute(incident_rows).all()
    incidents = {item.id: item for item in session.query(Incident).options(joinedload(Incident.district)).all()}
    incident = incidents.get(incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    ranking = rank_assessed_incidents(incidents.values())

    # Serialize plan validation with inventory writes. Recheck inputs under the lock.
    session.execute(text("BEGIN IMMEDIATE"))
    if assessed_rows != session.execute(incident_rows).all():
        raise HTTPException(status_code=409, detail="Incidents changed during assessment. Generate a new recommendation.")
    plan = _plan_ranked_allocation(session, incident, incidents, ranking)
    if plan.priority_rank is None:
        raise HTTPException(status_code=409, detail=plan.decision_reason)
    allowed = {
        option.resource_id: option.recommended_quantity
        for item in plan.requirements for option in item.local_recommendations
    }
    allowed.update({
        option.resource_id: option.quantity
        for item in plan.requirements for option in item.backup_recommendations
    })
    for resource_id, _ in lines:
        if session.get(Resource, resource_id) is None:
            raise HTTPException(status_code=404, detail=f"Resource {resource_id} not found")
    if any(quantity > allowed.get(resource_id, 0) for resource_id, quantity in lines):
        raise HTTPException(status_code=409, detail="Allocation no longer fits the priority plan. Generate a new recommendation.")

    committed: list[ResourceAllocation] = []
    for resource_id, quantity in lines:
        resource = session.get(Resource, resource_id)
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
