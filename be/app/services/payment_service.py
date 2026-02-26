"""支付服务"""

import time
import uuid
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.core.config import settings
from app.models.payment_order import PaymentOrder, PaymentOrderStatus
from app.schemas.payment import PaymentOrderCreate, QuotaPriceRequest


class PaymentService:
    """支付服务"""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_order(
        self, user_id: int, order_data: PaymentOrderCreate
    ) -> PaymentOrder:
        """创建支付订单

        Args:
            user_id: 用户ID
            order_data: 订单数据

        Returns:
            创建的订单对象
        """
        # 生成唯一订单号
        order_no = self._generate_order_no()

        # 计算过期时间
        expires_at = int(time.time()) + (settings.ORDER_EXPIRE_MINUTES * 60)

        # 创建订单
        order = PaymentOrder(
            order_no=order_no,
            user_id=user_id,
            amount=order_data.amount,
            quota_count=order_data.quota_count,
            status=PaymentOrderStatus.PENDING,
            expires_at=expires_at,
        )
        self.db.add(order)
        await self.db.commit()
        await self.db.refresh(order)

        logger.info(f"创建支付订单: {order_no}, 用户: {user_id}, 金额: {order_data.amount}分")
        return order

    async def get_order(self, order_no: str) -> Optional[PaymentOrder]:
        """获取订单

        Args:
            order_no: 订单号

        Returns:
            订单对象或None
        """
        stmt = select(PaymentOrder).where(PaymentOrder.order_no == order_no)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_orders(
        self, user_id: int, limit: int = 50
    ) -> list[PaymentOrder]:
        """获取用户订单列表

        Args:
            user_id: 用户ID
            limit: 返回数量限制

        Returns:
            订单列表
        """
        stmt = (
            select(PaymentOrder)
            .where(PaymentOrder.user_id == user_id)
            .order_by(PaymentOrder.created_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def mark_order_paid(
        self, order_no: str, transaction_id: str
    ) -> Optional[PaymentOrder]:
        """标记订单为已支付

        Args:
            order_no: 订单号
            transaction_id: 微信交易号

        Returns:
            更新后的订单对象，如果订单不存在返回None
        """
        order = await self.get_order(order_no)
        if order is None:
            return None

        # 检查订单状态，防止重复处理
        if order.status == PaymentOrderStatus.PAID:
            logger.warning(f"订单 {order_no} 已经是已支付状态")
            return order

        # 更新订单状态
        order.status = PaymentOrderStatus.PAID
        order.transaction_id = transaction_id
        order.paid_at = int(time.time())

        await self.db.commit()
        await self.db.refresh(order)

        logger.info(f"订单支付成功: {order_no}, 交易号: {transaction_id}")
        return order

    async def cancel_order(self, order_no: str) -> Optional[PaymentOrder]:
        """取消订单

        Args:
            order_no: 订单号

        Returns:
            更新后的订单对象，如果订单不存在返回None
        """
        order = await self.get_order(order_no)
        if order is None:
            return None

        # 只有待支付的订单可以取消
        if order.status != PaymentOrderStatus.PENDING:
            logger.warning(f"订单 {order_no} 状态不是待支付，无法取消")
            return order

        order.status = PaymentOrderStatus.CANCELLED
        await self.db.commit()
        await self.db.refresh(order)

        logger.info(f"订单已取消: {order_no}")
        return order

    async def expire_order(self, order_no: str) -> Optional[PaymentOrder]:
        """标记订单为已过期

        Args:
            order_no: 订单号

        Returns:
            更新后的订单对象，如果订单不存在返回None
        """
        order = await self.get_order(order_no)
        if order is None:
            return None

        # 只有待支付的订单可以过期
        if order.status != PaymentOrderStatus.PENDING:
            return order

        order.status = PaymentOrderStatus.EXPIRED
        await self.db.commit()
        await self.db.refresh(order)

        logger.info(f"订单已过期: {order_no}")
        return order

    async def cleanup_expired_orders(self) -> int:
        """清理所有过期的待支付订单

        Returns:
            清理的订单数量
        """
        now = int(time.time())
        stmt = (
            update(PaymentOrder)
            .where(PaymentOrder.status == PaymentOrderStatus.PENDING)
            .where(PaymentOrder.expires_at < now)
            .values(status=PaymentOrderStatus.EXPIRED)
            .execution_options(synchronize_session="fetch")
        )
        result = await self.db.execute(stmt)
        await self.db.commit()

        count = result.rowcount
        if count > 0:
            logger.info(f"清理了 {count} 个过期订单")
        return count

    def _generate_order_no(self) -> str:
        """生成唯一订单号

        格式: PO + 时间戳后10位 + 随机6位
        """
        timestamp = str(int(time.time()))[-10:]
        random_str = uuid.uuid4().hex[:6].upper()
        return f"PO{timestamp}{random_str}"

    @staticmethod
    def calculate_quota_price(quota_count: int) -> dict:
        """计算次数对应的价格

        套餐规则：
        - 5次: 500分 (5元)
        - 12次: 1000分 (10元)
        - 25次: 2000分 (20元)
        - 72次: 5000分 (50元)
        - 167次: 10000分 (100元)

        自定义次数折扣规则：
        - < 10元: 100% (原价，1次 = 1元)
        - < 20元: 90% (1次 ≈ 0.9元)
        - < 50元: 80% (1次 ≈ 0.8元)
        - < 100元: 70% (1次 ≈ 0.7元)
        - >= 100元: 60% (1次 ≈ 0.6元)

        Args:
            quota_count: 次数

        Returns:
            包含 amount, quota_count, discount, final_amount 的字典
        """
        # 固定套餐价格（分）
        package_prices = {
            5: 500,
            12: 1000,
            25: 2000,
            72: 5000,
            167: 10000,
        }

        # 如果是固定套餐，使用套餐价格
        if quota_count in package_prices:
            return {
                "amount": package_prices[quota_count],
                "quota_count": quota_count,
                "discount": 100,
                "final_amount": package_prices[quota_count],
            }

        # 自定义次数按折扣计算
        # 原价：1次 = 1元 = 100分
        original_amount = quota_count * 100

        # 根据金额确定折扣
        if original_amount < 1000:  # < 10元
            discount = 100
        elif original_amount < 2000:  # < 20元
            discount = 90
        elif original_amount < 5000:  # < 50元
            discount = 80
        elif original_amount < 10000:  # < 100元
            discount = 70
        else:  # >= 100元
            discount = 60

        # 计算折后金额（向上取整到分）
        final_amount = (original_amount * discount + 99) // 100

        return {
            "amount": original_amount,
            "quota_count": quota_count,
            "discount": discount,
            "final_amount": final_amount,
        }
