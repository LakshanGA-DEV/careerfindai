from datetime import datetime

from sqlalchemy import JSON, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAt, utcnow


class ModelCall(Base, CreatedAt):
    """One request to the optional language model, including failures and fallbacks."""

    __tablename__ = "model_calls"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    task: Mapped[str] = mapped_column(String(40), index=True)
    prompt_version: Mapped[str] = mapped_column(String(20))
    provider: Mapped[str] = mapped_column(String(120))
    model: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(20), index=True)
    is_fallback: Mapped[bool] = mapped_column(default=False)
    attempt: Mapped[int] = mapped_column(default=1)
    input_tokens: Mapped[int] = mapped_column(default=0)
    output_tokens: Mapped[int] = mapped_column(default=0)
    estimated_cost_usd: Mapped[float] = mapped_column(default=0)
    latency_ms: Mapped[int] = mapped_column(default=0)
    error: Mapped[str] = mapped_column(String(400), default="")

    __table_args__ = (Index("ix_model_calls_created_at", "created_at"),)


class ModelCache(Base, CreatedAt):
    __tablename__ = "model_cache"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    task: Mapped[str] = mapped_column(String(40))
    model: Mapped[str] = mapped_column(String(80))
    output: Mapped[dict] = mapped_column(JSON)


class ProductEvent(Base, CreatedAt):
    __tablename__ = "product_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(40))

    __table_args__ = (
        Index("ix_product_events_name_created", "name", "created_at"),
        Index("ix_product_events_user_created", "user_id", "created_at"),
    )


class ErrorRecord(Base, CreatedAt):
    __tablename__ = "system_errors"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[str] = mapped_column(String(32))
    location: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(80))
    detail: Mapped[str] = mapped_column(Text)


class SystemState(Base):
    """Small key/value store for counters and heartbeats shared between processes."""

    __tablename__ = "system_state"

    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    value: Mapped[int] = mapped_column(default=0)
    updated_at: Mapped[datetime] = mapped_column(default=utcnow, onupdate=utcnow)
