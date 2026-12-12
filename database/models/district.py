from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class District(Base):
    __tablename__ = "districts"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    province: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.current_timestamp(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.current_timestamp(), onupdate=func.current_timestamp(), nullable=False)

    incidents: Mapped[list["Incident"]] = relationship(back_populates="district")
    resources: Mapped[list["Resource"]] = relationship(back_populates="district")
    requested_backup_requests: Mapped[list["BackupResourceRequest"]] = relationship(foreign_keys="BackupResourceRequest.requesting_district_id", back_populates="requesting_district")
    providing_backup_requests: Mapped[list["BackupResourceRequest"]] = relationship(foreign_keys="BackupResourceRequest.providing_district_id", back_populates="providing_district")
