"""CMS, notifications, audit log, and backward-compatible legacy result models."""

from __future__ import annotations

from sqlalchemy.orm import Mapped, relationship

from backend.python_service.extensions import BaseModel, db
from backend.python_service.models.user import TimestampMixin, User, utcnow


class LandingPageSection(TimestampMixin, BaseModel):
    __tablename__ = "landing_page_sections"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False, unique=True)
    order = db.Column(db.Integer, default=0, nullable=False)

    items: Mapped[list[LandingPageItem]] = relationship(
        "LandingPageItem",
        back_populates="section",
        lazy=True,
        cascade="all, delete-orphan",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "order": self.order,
            "items": sorted(
                [item.to_dict() for item in self.items], key=lambda x: x["order"]
            ),
        }


class LandingPageItem(TimestampMixin, BaseModel):
    __tablename__ = "landing_page_items"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    link = db.Column(db.String(255), nullable=False, default="#")
    order = db.Column(db.Integer, default=0, nullable=False)
    section_id = db.Column(
        db.Integer, db.ForeignKey("landing_page_sections.id", ondelete="CASCADE"), nullable=False
    )

    section: Mapped[LandingPageSection | None] = relationship("LandingPageSection", back_populates="items")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "link": self.link,
            "order": self.order,
            "section_id": self.section_id,
        }


class ResultCircular(BaseModel):
    """Preserves the existing examination_results table for public UG/PG result PDF circulars."""

    __tablename__ = "examination_results"

    id = db.Column(db.Integer, primary_key=True)
    parent_level = db.Column(db.String(20), nullable=False, index=True)
    program = db.Column(db.String(50), nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    result_link = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "parent_level": self.parent_level,
            "program": self.program,
            "title": self.title,
            "result_link": self.result_link,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class StudentResult(BaseModel):
    """Legacy flat result table retained for backward compatibility with existing records."""

    __tablename__ = "student_results"

    id = db.Column(db.Integer, primary_key=True)
    registration_number = db.Column(db.String(50), nullable=False, index=True)
    subject = db.Column(db.String(150), nullable=False)
    grade = db.Column(db.String(5), nullable=False)
    credits = db.Column(db.Integer, nullable=False)
    semester = db.Column(db.String(20), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "registration_number": self.registration_number,
            "subject": self.subject,
            "grade": self.grade,
            "credits": self.credits,
            "semester": self.semester,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Notification(TimestampMixin, BaseModel):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    # None = broadcast to all users; otherwise student, faculty, or admin
    target_role = db.Column(db.String(20), nullable=True, index=True)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    # announcement, assignment, exam, attendance, system
    category = db.Column(db.String(30), nullable=False, default="announcement")
    link = db.Column(db.String(255), nullable=True)
    is_read = db.Column(db.Boolean, nullable=False, default=False)
    created_by_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    recipient: Mapped[User | None] = relationship("User", foreign_keys=[user_id])
    creator: Mapped[User | None] = relationship("User", foreign_keys=[created_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "target_role": self.target_role,
            "title": self.title,
            "message": self.message,
            "category": self.category,
            "link": self.link,
            "is_read": self.is_read,
            "created_by_id": self.created_by_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ActivityLog(BaseModel):
    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action = db.Column(db.String(60), nullable=False, index=True)
    entity_type = db.Column(db.String(40), nullable=False)
    entity_id = db.Column(db.Integer, nullable=True)
    details = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)

    actor: Mapped[User | None] = relationship("User", foreign_keys=[actor_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "actor_id": self.actor_id,
            "actor_username": self.actor.username if self.actor else "system",
            "action": self.action,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "details": self.details,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
