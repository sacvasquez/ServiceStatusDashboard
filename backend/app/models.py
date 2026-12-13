
from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    BigInteger,
    String,
    Boolean,
    Float,
    DateTime,
    Text,
    ForeignKey
)
from sqlalchemy.orm import relationship

from .database import Base


class MonitoringTarget(Base):
    __tablename__ = "monitoring_targets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    address = Column(String(500), nullable=False)
    target_type = Column(String(30), nullable=False)
    monitoring_method = Column(String(20), nullable=False)

    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    results = relationship(
        "MonitoringResult",
        back_populates="target",
        cascade="all, delete-orphan",
        order_by="desc(MonitoringResult.checked_at)"
    )


class MonitoringResult(Base):
    __tablename__ = "monitoring_results"

    id = Column(BigInteger, primary_key=True, index=True)

    target_id = Column(
        Integer,
        ForeignKey("monitoring_targets.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    status = Column(String(20), nullable=False)
    response_time = Column(Float, nullable=True)
    status_code = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)

    checked_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        index=True
    )

    target = relationship(
        "MonitoringTarget",
        back_populates="results"
    )
