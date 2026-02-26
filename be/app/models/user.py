"""用户模型"""

import enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.model import Model
    from app.models.quota import Quota
    from app.models.subscription import Subscription
    from app.models.task import Task


class PlanType(str, enum.Enum):
    """订阅计划类型"""

    FREE = "free"
    BASIC = "basic"
    PRO = "pro"


class User(Base, TimestampMixin):
    """用户模型"""

    __tablename__ = "users"

    # 直接使用 Supabase User ID 作为主键
    id: Mapped[str] = mapped_column(String(36), primary_key=True, comment="Supabase Auth User ID")
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)  # 已弃用，由 Supabase 管理
    name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    plan_type: Mapped[PlanType] = mapped_column(
        Enum(PlanType), default=PlanType.FREE, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # 关系
    models: Mapped[list["Model"]] = relationship(
        "Model", back_populates="user", cascade="all, delete-orphan"
    )
    tasks: Mapped[list["Task"]] = relationship(
        "Task", back_populates="user", cascade="all, delete-orphan"
    )
    subscription: Mapped[Optional["Subscription"]] = relationship(
        "Subscription", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    quota: Mapped[Optional["Quota"]] = relationship(
        "Quota", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, plan={self.plan_type})>"
