"""换装任务模型"""

import enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Enum, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.model_provider import ModelProvider

if TYPE_CHECKING:
    from app.models.model import Model
    from app.models.task_result import TaskResult
    from app.models.user import User


class TaskStatus(str, enum.Enum):
    """任务状态"""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Task(Base, TimestampMixin):
    """换装任务模型"""

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("models.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # 任务配置
    provider: Mapped[ModelProvider] = mapped_column(
        Enum(ModelProvider), default=ModelProvider.MOCK, nullable=False
    )
    clothing_image_url: Mapped[str] = mapped_column(Text, nullable=False)
    poses: Mapped[list[str]] = mapped_column(JSON, default=list)
    settings: Mapped[dict] = mapped_column(JSON, default=dict)

    # 任务状态
    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus), default=TaskStatus.PENDING, nullable=False
    )
    progress: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # 时间戳
    started_at: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    completed_at: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # 关系
    user: Mapped["User"] = relationship("User", back_populates="tasks")
    model: Mapped["Model"] = relationship("Model", back_populates="tasks")
    results: Mapped[list["TaskResult"]] = relationship(
        "TaskResult", back_populates="task", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Task(id={self.id}, user_id={self.user_id}, status={self.status})>"
