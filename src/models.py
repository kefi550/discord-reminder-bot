from datetime import datetime, time, timezone
from sqlalchemy import BigInteger, DateTime, Integer, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column
from db import Base


class Reminder(Base):
    __tablename__ = "reminders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    guild_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    channel_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    # one-time: remind_at is set, recurrence is None
    # recurring: remind_at is None, recurrence + recurrence_time are set
    remind_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # "daily" | "weekly:Mon,Wed" | "monthly:15"
    recurrence: Mapped[str | None] = mapped_column(String(64), nullable=True)
    recurrence_time: Mapped[time | None] = mapped_column(Time, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
