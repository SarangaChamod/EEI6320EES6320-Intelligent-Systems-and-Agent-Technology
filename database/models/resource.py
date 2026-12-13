from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class Resource(Base):
    __tablename__ = "resources"
    __table_args__ = (
        CheckConstraint("total_quantity >= 0", name="ck_resources_total_quantity_nonnegative"),
        CheckConstraint("available_quantity >= 0", name="ck_resources_available_quantity_nonnegative"),
        CheckConstraint("available_quantity <= total_quantity", name="ck_resources_available_not_over_total"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id", ondelete="RESTRICT"), nullable=False, index=True)
    total_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    available_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Available")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.current_timestamp(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.current_timestamp(), onupdate=func.current_timestamp(), nullable=False)

    district: Mapped["District"] = relationship(back_populates="resources")
    allocations: Mapped[list["ResourceAllocation"]] = relationship(back_populates="resource")
    backup_requests: Mapped[list["BackupResourceRequest"]] = relationship(back_populates="resource")

    @property
    def allocated_quantity(self) -> int:
        """Quantity currently unavailable from this inventory record.

        The existing schema stores total and available quantities. Deriving this
        value keeps the invariant ``available + allocated = total`` without a
        second mutable counter that could drift from the source of truth.
        """
        return self.total_quantity - self.available_quantity
