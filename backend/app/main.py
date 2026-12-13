
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from sqlalchemy.orm import Session, selectinload

from .database import Base, engine, get_db
from . import models
from .models import MonitoringTarget, MonitoringResult
from .schemas import TargetCreate
from .services.monitoring_service import check_target
from .scheduler import start_scheduler, stop_scheduler
from .services.cleanup_service import cleanup_old_results


ROOT_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = ROOT_DIR / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):

    Base.metadata.create_all(bind=engine)

    cleanup_old_results()
    start_scheduler()

    yield

    stop_scheduler()


app = FastAPI(
    title="Server Monitoring Dashboard",
    description="Monitor servers, websites and APIs.",
    version="1.0.0",
    lifespan=lifespan
)


app.mount(
    "/static",
    StaticFiles(directory=str(FRONTEND_DIR)),
    name="static"
)


@app.get("/")
def dashboard():

    return FileResponse(
        FRONTEND_DIR / "index.html"
    )


@app.get("/api/targets")
def get_targets(db: Session = Depends(get_db)):

    targets = (
        db.query(MonitoringTarget)
        .options(selectinload(MonitoringTarget.results))
        .order_by(MonitoringTarget.id.desc())
        .all()
    )

    response = []

    for target in targets:

        latest = (
            target.results[0]
            if target.results
            else None
        )

        response.append({
            "id": target.id,
            "name": target.name,
            "address": target.address,
            "target_type": target.target_type,
            "monitoring_method": target.monitoring_method,
            "is_active": target.is_active,
            "created_at": target.created_at,
            "latest_result": {
                "status": latest.status,
                "response_time": latest.response_time,
                "checked_at": latest.checked_at
            } if latest else None
        })

    return response


@app.post("/api/targets")
def add_target(
    payload: TargetCreate,
    db: Session = Depends(get_db)
):

    if payload.monitoring_method == "HTTP":
        if not payload.address.startswith(
            ("http://", "https://")
        ):
            raise HTTPException(
                status_code=400,
                detail="HTTP targets must start with http:// or https://"
            )

    target = MonitoringTarget(
        name=payload.name,
        address=payload.address,
        target_type=payload.target_type,
        monitoring_method=payload.monitoring_method
    )

    db.add(target)
    db.commit()
    db.refresh(target)

    return {
        "message": "Monitoring target added successfully.",
        "id": target.id
    }


@app.post("/api/targets/{target_id}/check")
def manual_check(
    target_id: int,
    db: Session = Depends(get_db)
):

    target = db.query(MonitoringTarget).filter(
        MonitoringTarget.id == target_id
    ).first()

    if not target:
        raise HTTPException(
            status_code=404,
            detail="Monitoring target not found."
        )

    result = check_target(db, target)

    return {
        "message": "Monitoring check completed.",
        "status": result.status,
        "response_time": result.response_time,
        "status_code": result.status_code
    }


@app.delete("/api/targets/{target_id}")
def delete_target(
    target_id: int,
    db: Session = Depends(get_db)
):

    target = db.query(MonitoringTarget).filter(
        MonitoringTarget.id == target_id
    ).first()

    if not target:
        raise HTTPException(
            status_code=404,
            detail="Monitoring target not found."
        )

    db.delete(target)
    db.commit()

    return {
        "message": "Monitoring target deleted successfully."
    }


@app.get("/api/results")
def get_results(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db)
):

    records = (
        db.query(MonitoringResult)
        .order_by(MonitoringResult.checked_at.desc())
        .limit(limit)
        .all()
    )

    return [
        {
            "id": record.id,
            "target_id": record.target_id,
            "target_name": record.target.name,
            "status": record.status,
            "response_time": record.response_time,
            "status_code": record.status_code,
            "error_message": record.error_message,
            "checked_at": record.checked_at
        }
        for record in records
    ]


@app.get("/api/stats")
def get_stats(db: Session = Depends(get_db)):

    targets = (
        db.query(MonitoringTarget)
        .options(selectinload(MonitoringTarget.results))
        .filter(MonitoringTarget.is_active == True)
        .all()
    )

    online = 0
    offline = 0

    for target in targets:

        if not target.results:
            continue

        if target.results[0].status == "Online":
            online += 1
        else:
            offline += 1

    return {
        "total": len(targets),
        "online": online,
        "offline": offline,
        "unchecked": len(targets) - online - offline
    }


@app.patch("/api/targets/{target_id}/toggle")
def toggle_target(
    target_id: int,
    db: Session = Depends(get_db)
):

    target = db.query(MonitoringTarget).filter(
        MonitoringTarget.id == target_id
    ).first()

    if not target:
        raise HTTPException(
            status_code=404,
            detail="Monitoring target not found."
        )

    target.is_active = not target.is_active

    db.commit()

    return {
        "id": target.id,
        "is_active": target.is_active
    }
