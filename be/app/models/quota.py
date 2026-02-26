"""配额模型"""

from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User


class Quota(Base, TimestampMixin):
    """配额模型"""

    __tablename__ = "quotas"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )

    plan_type: Mapped[str] = mapped_column(String(50), nullable=False)
    used_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    limit: Mapped[int] = mapped_column(Integer, nullable=False)
    reset_at: Mapped[int] = mapped_column(Integer, nullable=False)

    # 关系
    user: Mapped["User"] = relationship("User", back_populates="quota")

    @property
    def remaining(self) -> int:
        """剩余配额"""
        if self.limit == -1:  # 无限配额
            return -1
        return max(0, self.limit - self.used_count)

    @property
    def is_unlimited(self) -> bool:
        """是否为无限配额"""
        return self.limit == -1

    def __repr__(self) -> str:
        return f"<Quota(id={self.id}, user_id={self.user_id}, used={self.used_count}/{self.limit})>"
