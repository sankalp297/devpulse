import httpx
import time
from datetime import datetime
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models import Monitor, CheckLog


def check_all_monitors():
    """Ping every monitored URL and log the result"""
    db = SessionLocal()
    try:
        monitors = db.query(Monitor).all()
        for monitor in monitors:
            check_single_monitor(db, monitor)
        db.commit()
    finally:
        db.close()


def check_single_monitor(db: Session, monitor: Monitor):
    """Check one URL and update its status"""
    try:
        start = time.time()
        response = httpx.get(monitor.url, timeout=10, follow_redirects=True)
        response_time = round((time.time() - start) * 1000, 2)

        monitor.is_up = response.status_code < 400
        monitor.response_time_ms = response_time
        monitor.last_checked = datetime.utcnow()

        log = CheckLog(
            monitor_id=monitor.id,
            is_up=monitor.is_up,
            response_time_ms=response_time,
            status_code=response.status_code,
            checked_at=datetime.utcnow(),
        )
    except Exception as e:
        monitor.is_up = False
        monitor.response_time_ms = None
        monitor.last_checked = datetime.utcnow()

        log = CheckLog(
            monitor_id=monitor.id,
            is_up=False,
            error=str(e)[:200],
            checked_at=datetime.utcnow(),
        )

    db.add(log)
