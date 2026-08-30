from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from apscheduler.schedulers.background import BackgroundScheduler
from app.database import engine, get_db, Base
from app.models import Monitor, CheckLog
from app.checker import check_all_monitors
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse


# Start the background health checker on app startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    scheduler = BackgroundScheduler()
    scheduler.add_job(check_all_monitors, "interval", seconds=60)
    scheduler.start()
    # Run first check immediately
    check_all_monitors()
    yield
    scheduler.shutdown()


app = FastAPI(title="DevPulse", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/")
def serve_frontend():
    return FileResponse("app/static/index.html")


@app.get("/health")
def health():
    return {"status": "ok", "service": "devpulse"}


@app.post("/api/monitors")
def add_monitor(name: str, url: str, db: Session = Depends(get_db)):
    """Add a new URL to monitor"""
    if not url.startswith("http"):
        url = "https://" + url
    monitor = Monitor(name=name, url=url)
    db.add(monitor)
    db.commit()
    db.refresh(monitor)
    return monitor


@app.get("/api/monitors")
def list_monitors(db: Session = Depends(get_db)):
    """Get all monitors with current status"""
    monitors = db.query(Monitor).all()
    result = []
    for m in monitors:
        result.append(
            {
                "id": m.id,
                "name": m.name,
                "url": m.url,
                "is_up": m.is_up,
                "response_time_ms": m.response_time_ms,
                "last_checked": m.last_checked,
            }
        )
    return result


@app.delete("/api/monitors/{monitor_id}")
def delete_monitor(monitor_id: int, db: Session = Depends(get_db)):
    """Remove a monitor"""
    monitor = db.query(Monitor).filter(Monitor.id == monitor_id).first()
    if not monitor:
        raise HTTPException(status_code=404, detail="Monitor not found")
    db.query(CheckLog).filter(CheckLog.monitor_id == monitor_id).delete()
    db.delete(monitor)
    db.commit()
    return {"message": "deleted"}


@app.get("/api/monitors/{monitor_id}/history")
def get_history(monitor_id: int, db: Session = Depends(get_db)):
    """Get last 24 hours of check logs"""
    since = datetime.utcnow() - timedelta(hours=24)
    logs = (
        db.query(CheckLog)
        .filter(CheckLog.monitor_id == monitor_id)
        .filter(CheckLog.checked_at >= since)
        .order_by(CheckLog.checked_at.desc())
        .limit(1440)
        .all()
    )
    return [
        {
            "is_up": log.is_up,
            "response_time_ms": log.response_time_ms,
            "status_code": log.status_code,
            "error": log.error,
            "checked_at": log.checked_at,
        }
        for log in logs
    ]


@app.get("/api/status")
def public_status(db: Session = Depends(get_db)):
    """Public status page data — no auth needed"""
    monitors = db.query(Monitor).all()
    return {
        "page_name": "DevPulse Status",
        "updated_at": datetime.utcnow(),
        "services": [
            {
                "name": m.name,
                "is_up": m.is_up,
                "response_time_ms": m.response_time_ms,
                "last_checked": m.last_checked,
            }
            for m in monitors
        ],
    }
