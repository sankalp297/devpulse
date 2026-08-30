from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float
from app.database import Base


class Monitor(Base):
    __tablename__ = "monitors"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    url = Column(String, nullable=False)
    is_up = Column(Boolean, default=True)
    last_checked = Column(DateTime, nullable=True)
    response_time_ms = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class CheckLog(Base):
    __tablename__ = "check_logs"

    id = Column(Integer, primary_key=True, index=True)
    monitor_id = Column(Integer, nullable=False)
    is_up = Column(Boolean, nullable=False)
    response_time_ms = Column(Float, nullable=True)
    status_code = Column(Integer, nullable=True)
    error = Column(String, nullable=True)
    checked_at = Column(DateTime, default=datetime.utcnow)
