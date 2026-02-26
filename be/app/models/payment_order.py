"""支付订单模型"""

import enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User


class PaymentOrderStatus(str, enum.Enum):
    """支付订单状态"""

    PENDING = "pending"  # 待支付
    PAID = "paid"  # 已支付
    EXPIRED = "expired"  # 已过期
    CANCELLED = "cancelled"  # 已取消


class PaymentOrder(Base, TimestampMixin):
    """支付订单模型"""

    __tablename__ = "payment_orders"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_no: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    amount: Mapped[int] = mapped_column(Integer, nullable=False)  # 金额（分）
    quota_count: Mapped[int] = mapped_column(Integer, nullable=False)  # 购买次数
    status: Mapped[PaymentOrderStatus] = mapped_column(
        Enum(PaymentOrderStatus),
        default=PaymentOrderStatus.PENDING,
        nullable=False,
    )

    # 微信支付相关信息
    transaction_id: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )  # 微信交易号
    paid_at: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 支付时间戳

    # 过期时间
    expires_at: Mapped[int] = mapped_column(Integer, nullable=False)

    # 关系
    user: Mapped["User"] = relationship("User", backref="payment_orders")

    def __repr__(self) -> str:
        return f"<PaymentOrder(id={self.id}, order_no={self.order_no}, status={self.status})>"
