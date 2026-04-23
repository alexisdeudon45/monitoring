from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import String, Float, Integer, DateTime, JSON, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class MetricSnapshot(Base):
    __tablename__ = "metric_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    domain: Mapped[str] = mapped_column(String(64), index=True)  # cpu, ram, disk, etc.
    raw_data: Mapped[Dict[str, Any]] = mapped_column(JSON)
    parsed_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    domain: Mapped[str] = mapped_column(String(64), index=True)
    health_score: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(32))  # healthy, warning, critical
    insights: Mapped[str] = mapped_column(Text)
    recommendations: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    raw_analysis: Mapped[Dict[str, Any]] = mapped_column(JSON)


class SystemReport(Base):
    __tablename__ = "system_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    overall_score: Mapped[float] = mapped_column(Float)
    overall_status: Mapped[str] = mapped_column(String(32))
    domain_scores: Mapped[Dict[str, Any]] = mapped_column(JSON)
    summary: Mapped[str] = mapped_column(Text)
    full_report: Mapped[Dict[str, Any]] = mapped_column(JSON)


class ScheduledTask(Base):
    __tablename__ = "scheduled_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(256))
    cron_expression: Mapped[str] = mapped_column(String(128))
    enabled: Mapped[bool] = mapped_column(default=True)
    last_run: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    next_run: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    config: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
