from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class BackupResourceRequest(Base):
    __tablename__ = "backup_resource_requests"
    __table_args__ = (
        CheckConstraint("requested_quantity > 0", name="ck_backup_requests_requested_positive"),
        CheckConstraint("approved_quantity >= 0", name="ck_backup_requests_approved_nonnegative"),
        CheckConstraint("approved_quantity <= requested_quantity", name="ck_backup_requests_approved_not_over_requested"),
        CheckConstraint("requesting_district_id <> providing_district_id", name="ck_backup_requests_districts_different"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id", ondelete="RESTRICT"), nullable=False, index=True)
    requesting_district_id: Mapped[int] = mapped_column(ForeignKey("districts.id", ondelete="RESTRICT"), nullable=False, index=True)
    providing_district_id: Mapped[int] = mapped_column(ForeignKey("districts.id", ondelete="RESTRICT"), nullable=False, index=True)
    resource_id: Mapped[int] = mapped_column(ForeignKey("resources.id", ondelete="RESTRICT"), nullable=False, index=True)
    requested_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    approved_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    request_status: Mapped[str] = mapped_column(String(20), nullable=False, default="Pending")
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    dispatched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.current_timestamp(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.current_timestamp(), onupdate=func.current_timestamp(), nullable=False)

    incident: Mapped["Incident"] = relationship(back_populates="backup_requests")
    requesting_district: Mapped["District"] = relationship(foreign_keys=[requesting_district_id], back_populates="requested_backup_requests")
    providing_district: Mapped["District"] = relationship(foreign_keys=[providing_district_id], back_populates="providing_backup_requests")
    resource: Mapped["Resource"] = relationship(back_populates="backup_requests")
