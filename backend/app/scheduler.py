
import os

from apscheduler.schedulers.background import BackgroundScheduler

from .database import SessionLocal
from .models import MonitoringTarget
from .services.monitoring_service import check_target
from .services.cleanup_service import cleanup_old_results


scheduler = BackgroundScheduler()


def run_scheduled_checks():

    db = SessionLocal()

    try:
        targets = (
            db.query(MonitoringTarget)
            .filter(MonitoringTarget.is_active == True)
            .all()
        )

        for target in targets:
            try:
                check_target(db, target)

                print(
                    f"Checked: {target.name}"
                )

            except Exception as error:
                db.rollback()

                print(
                    f"Monitoring error for {target.name}: {error}"
                )

    finally:
        db.close()


def start_scheduler():

    interval = int(
        os.getenv("MONITOR_INTERVAL_SECONDS", "300")
    )

    scheduler.add_job(
        run_scheduled_checks,
        trigger="interval",
        seconds=interval,
        id="monitoring_job",
        max_instances=1,
        coalesce=True,
        replace_existing=True
    )

    scheduler.add_job(
        cleanup_old_results,
        trigger="cron",
        hour=3,
        minute=0,
        id="cleanup_job",
        max_instances=1,
        replace_existing=True
    )

    scheduler.start()


def stop_scheduler():

    if scheduler.running:
        scheduler.shutdown(wait=False)
