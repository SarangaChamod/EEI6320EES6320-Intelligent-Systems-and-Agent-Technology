from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class Incident(Base):
    __tablename__ = "incidents"
    __table_args__ = (
        CheckConstraint("affected_population >= 0", name="ck_incidents_affected_population_nonnegative"),
        CheckConstraint("medical_needs >= 0", name="ck_incidents_medical_needs_nonnegative"),
        CheckConstraint("vulnerable_people >= 0", name="ck_incidents_vulnerable_people_nonnegative"),
        CheckConstraint("risk_score >= 0 AND risk_score <= 100", name="ck_incidents_risk_score_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    disaster_type: Mapped[str] = mapped_column(String(50), nullable=False)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id", ondelete="RESTRICT"), nullable=False, index=True)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    affected_population: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    medical_needs: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    vulnerable_people: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    risk_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    priority_level: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Open")
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.current_timestamp(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.current_timestamp(), onupdate=func.current_timestamp(), nullable=False)

    district: Mapped["District"] = relationship(back_populates="incidents")
    allocations: Mapped[list["ResourceAllocation"]] = relationship(back_populates="incident")
    backup_requests: Mapped[list["BackupResourceRequest"]] = relationship(back_populates="incident")
