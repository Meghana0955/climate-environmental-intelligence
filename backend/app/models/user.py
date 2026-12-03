"""User accounts. A user may sign in with a password, Google, or both."""

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    # Null for accounts created through Google sign-in only.
    password_hash: Mapped[Optional[str]] = mapped_column(String(255))
    # Google's stable account id ("sub" claim); null for password-only accounts.
    google_sub: Mapped[Optional[str]] = mapped_column(String(64), unique=True)
    role: Mapped[str] = mapped_column(String(20), default="user")  # "user" | "admin"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
