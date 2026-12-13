
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict


class TargetCreate(BaseModel):
    name: str
    address: str
    target_type: Literal["Server", "Website", "API"]
    monitoring_method: Literal["ICMP", "HTTP"]


class TargetStatus(BaseModel):
    id: int
    name: str
    address: str
    target_type: str
    monitoring_method: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MonitoringResultResponse(BaseModel):
    id: int
    target_id: int
    status: str
    response_time: Optional[float] = None
    status_code: Optional[int] = None
    error_message: Optional[str] = None
    checked_at: datetime

    model_config = ConfigDict(from_attributes=True)
