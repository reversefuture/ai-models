"""支付相关API端点（手动确认支付模式）"""

import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, DbSession
from app.core.config import settings
from app.models.payment_order import PaymentOrderStatus
from app.schemas.payment import (
    PaymentOrderCreate,
    PaymentOrderDetailResponse,
    PaymentOrderResponse,
    QuotaPriceRequest,
    QuotaPriceResponse,
)
from app.services.payment_service import PaymentService
from app.services.quota_service import QuotaService

router = APIRouter()

# 固定套餐配置
PACKAGES = [
    {"amount": 500, "quota_count": 5, "name": "体验套餐"},
    {"amount": 1000, "quota_count": 12, "name": "基础套餐"},
    {"amount": 2000, "quota_count": 25, "name": "标准套餐"},
    {"amount": 5000, "quota_count": 72, "name": "高级套餐"},
    {"amount": 10000, "quota_count": 167, "name": "专业套餐"},
]


@router.get("/config")
async def get_payment_config():
    """获取支付配置（收款码和联系方式）"""
    return {
        "qr_code_url": settings.PAYMENT_QR_CODE_URL,
        "contact_info": settings.PAYMENT_CONTACT_INFO,
    }


@router.get("/packages", response_model=list[dict])
async def get_packages():
    """获取固定套餐列表"""
    return PACKAGES


@router.post("/orders", response_model=PaymentOrderResponse, status_code=status.HTTP_201_CREATED)
async def create_payment_order(
    order_data: PaymentOrderCreate,
    current_user: CurrentUser,
    db: DbSession,
):
    """创建支付订单"""

    payment_service = PaymentService(db)

    # 创建订单
    order = await payment_service.create_order(current_user.id, order_data)

    # 计算剩余秒数
    remaining_seconds = order.expires_at - int(time.time())

    return PaymentOrderResponse(
        id=order.id,
        order_no=order.order_no,
        amount=order.amount,
        quota_count=order.quota_count,
        status=order.status,
        qr_code_url=settings.PAYMENT_QR_CODE_URL,
        expires_at=order.expires_at,
        remaining_seconds=max(0, remaining_seconds),
        created_at=order.created_at,
    )


@router.get("/orders/{order_no}", response_model=PaymentOrderDetailResponse)
async def get_payment_order(
    order_no: str,
    current_user: CurrentUser,
    db: DbSession,
):
    """获取支付订单详情"""

    payment_service = PaymentService(db)
    order = await payment_service.get_order(order_no)

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="订单不存在",
        )

    # 验证订单所有权
    if order.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限访问此订单",
        )

    # 计算剩余秒数
    remaining_seconds = order.expires_at - int(time.time())

    return PaymentOrderDetailResponse(
        id=order.id,
        order_no=order.order_no,
        amount=order.amount,
        quota_count=order.quota_count,
        status=order.status,
        qr_code_url=settings.PAYMENT_QR_CODE_URL,
        expires_at=order.expires_at,
        remaining_seconds=max(0, remaining_seconds),
        created_at=order.created_at,
        transaction_id=order.transaction_id,
        paid_at=order.paid_at,
    )


@router.get("/orders/{order_no}/status")
async def get_payment_order_status(
    order_no: str,
    current_user: CurrentUser,
    db: DbSession,
):
    """查询支付订单状态"""

    payment_service = PaymentService(db)
    order = await payment_service.get_order(order_no)

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="订单不存在",
        )

    # 验证订单所有权
    if order.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限访问此订单",
        )

    # 检查订单是否过期
    if order.status == PaymentOrderStatus.PENDING:
        current_time = int(time.time())
        if current_time > order.expires_at:
            order = await payment_service.expire_order(order_no)

    return {"status": order.status, "order_no": order.order_no}


@router.get("/quota-price", response_model=QuotaPriceResponse)
async def calculate_quota_price(request: QuotaPriceRequest):
    """计算次数对应的价格"""

    price_info = PaymentService.calculate_quota_price(request.quota_count)

    return QuotaPriceResponse(**price_info)


@router.post("/orders/{order_no}/confirm")
async def confirm_payment_order(
    order_no: str,
    db: DbSession,
):
    """
    管理员手动确认支付

    注意：此接口应该添加管理员权限验证
    在生产环境中需要添加管理员角色检查
    """

    payment_service = PaymentService(db)
    order = await payment_service.get_order(order_no)

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="订单不存在",
        )

    # 只有待支付的订单可以确认
    if order.status != PaymentOrderStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"订单状态为 {order.status}，无法确认",
        )

    # 检查订单是否过期
    current_time = int(time.time())
    if current_time > order.expires_at:
        await payment_service.expire_order(order_no)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="订单已过期",
        )

    # 标记订单为已支付（使用订单号作为交易号）
    transaction_id = f"MANUAL_{order_no}"
    order = await payment_service.mark_order_paid(order_no, transaction_id)

    if order:
        # 增加用户配额
        quota_service = QuotaService(db)
        await quota_service.add_quota(order.user_id, order.quota_count)

        return {
            "status": "success",
            "message": f"订单 {order_no} 已确认为已支付，用户配额已增加 {order.quota_count} 次"
        }

    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="订单确认失败",
    )


@router.get("/admin/pending-orders")
async def get_pending_orders(
    db: DbSession,
    limit: int = 50,
):
    """
    获取所有待支付订单列表（管理员用）

    注意：此接口应该添加管理员权限验证
    在生产环境中需要添加管理员角色检查
    """

    from sqlalchemy import select
    from app.models.payment_order import PaymentOrder

    stmt = (
        select(PaymentOrder)
        .where(PaymentOrder.status == PaymentOrderStatus.PENDING)
        .order_by(PaymentOrder.created_at.desc())
        .limit(limit)
    )
    result = await db.execute(stmt)
    orders = result.scalars().all()

    # 转换为字典列表
    order_list = []
    for order in orders:
        remaining_seconds = order.expires_at - int(time.time())
        order_list.append({
            "id": order.id,
            "order_no": order.order_no,
            "user_id": order.user_id,
            "amount": order.amount,
            "quota_count": order.quota_count,
            "created_at": order.created_at,
            "expires_at": order.expires_at,
            "remaining_seconds": max(0, remaining_seconds),
            "is_expired": remaining_seconds <= 0,
        })

    return {"orders": order_list, "count": len(order_list)}


@router.get("/my-orders", response_model=list[PaymentOrderDetailResponse])
async def get_my_payment_orders(
    current_user: CurrentUser,
    db: DbSession,
    limit: int = 20,
):
    """获取当前用户的支付订单列表"""

    payment_service = PaymentService(db)
    orders = await payment_service.get_user_orders(current_user.id, limit)

    result = []
    for order in orders:
        remaining_seconds = order.expires_at - int(time.time())
        result.append(
            PaymentOrderDetailResponse(
                id=order.id,
                order_no=order.order_no,
                amount=order.amount,
                quota_count=order.quota_count,
                status=order.status,
                qr_code_url=settings.PAYMENT_QR_CODE_URL,
                expires_at=order.expires_at,
                remaining_seconds=max(0, remaining_seconds),
                created_at=order.created_at,
                transaction_id=order.transaction_id,
                paid_at=order.paid_at,
            )
        )

    return result
