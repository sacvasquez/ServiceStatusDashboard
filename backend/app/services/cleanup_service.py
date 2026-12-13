
import os

from datetime import datetime, timedelta

from ..database import SessionLocal
from ..models import MonitoringResult


def cleanup_old_results():

    retention_days = int(
        os.getenv("HISTORY_RETENTION_DAYS", "7")
    )

    cutoff_date = datetime.utcnow() - timedelta(
        days=retention_days
    )

    db = SessionLocal()

    try:
        deleted = (
            db.query(MonitoringResult)
            .filter(
                MonitoringResult.checked_at < cutoff_date
            )
            .delete(synchronize_session=False)
        )

        db.commit()

        print(
            f"Cleanup completed: {deleted} expired records deleted."
        )

    except Exception as error:
        db.rollback()
        print(f"Cleanup error: {error}")

    finally:
        db.close()
