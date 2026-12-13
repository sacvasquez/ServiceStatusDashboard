from sqlalchemy.orm import Session

from ..models import MonitoringResult, MonitoringTarget
from .http_service import check_website
from .icmp_service import ping_server


def check_target(db: Session, target: MonitoringTarget) -> MonitoringResult:
    if target.monitoring_method == "HTTP":
        check = check_website
    elif target.monitoring_method == "ICMP":
        check = ping_server
    else:
        raise ValueError(
            f"Unsupported monitoring method: {target.monitoring_method}"
        )

    outcome = check(target.address)
    result = MonitoringResult(
        target_id=target.id,
        status=outcome["status"],
        response_time=outcome["response_time"],
        status_code=outcome["status_code"],
        error_message=outcome["error_message"],
    )

    db.add(result)
    db.commit()
    db.refresh(result)

    return result