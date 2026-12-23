"""User authentication and token revocation models."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from flask import current_app, has_app_context
from sqlalchemy.orm import Mapped, relationship
from werkzeug.security import check_password_hash, generate_password_hash

from backend.python_service.extensions import BaseModel, db

if TYPE_CHECKING:
    from backend.python_service.models.academic import Faculty, Student


def utcnow() -> datetime:
    """Return current UTC timestamp (naive for SQLite/PostgreSQL consistency)."""
    return datetime.now(UTC).replace(tzinfo=None)


VALID_ROLES = ("admin", "faculty", "student")


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class User(TimestampMixin, BaseModel):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), nullable=False, unique=True, index=True)
    email = db.Column(db.String(120), nullable=True, unique=True, index=True)
    full_name = db.Column(db.String(120), nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, server_default="1")
    token_version = db.Column(db.Integer, nullable=False, default=1, server_default="1")
    reset_token_hash = db.Column(db.String(255), nullable=True, index=True)
    reset_token_expires_at = db.Column(db.DateTime, nullable=True)

    student_profile: Mapped[Student | None] = relationship(
        "Student", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    faculty_profile: Mapped[Faculty | None] = relationship(
        "Faculty", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )

    def __init__(self, username: str, role: str, **kwargs):
        super().__init__(**kwargs)
        self.username = username
        self.role = role

    def set_password(self, password: str) -> None:
        method = (
            current_app.config.get("PASSWORD_HASH_METHOD", "pbkdf2:sha256:600000")
            if has_app_context()
            else "pbkdf2:sha256:600000"
        )
        self.password_hash = generate_password_hash(password, method=method)

    def check_password(self, password: str) -> bool:
        if not self.password_hash or not password:
            return False
        return check_password_hash(self.password_hash, password)

    def bump_token_version(self) -> None:
        self.token_version = (self.token_version or 1) + 1

    def to_dict(self, include_profiles: bool = False) -> dict:
        data = {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "full_name": self.full_name or self.username,
            "role": self.role,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_profiles:
            if self.student_profile:
                data["student_id"] = self.student_profile.id
                data["registration_number"] = self.student_profile.registration_number
            if self.faculty_profile:
                data["faculty_id"] = self.faculty_profile.id
                data["employee_id"] = self.faculty_profile.employee_id
        return data


class RevokedToken(BaseModel):
    __tablename__ = "revoked_tokens"

    id = db.Column(db.Integer, primary_key=True)
    jti = db.Column(db.String(64), nullable=False, unique=True, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    expires_at = db.Column(db.DateTime, nullable=False, index=True)
    revoked_at = db.Column(db.DateTime, default=utcnow, nullable=False)
