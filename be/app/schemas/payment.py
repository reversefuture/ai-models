"""支付相关的 Pydantic 模型"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.payment_order import PaymentOrderStatus


class PaymentOrderCreate(BaseModel):
    """创建支付订单请求"""

    amount: int = Field(..., ge=1, description="金额（分）")
    quota_count: int = Field(..., ge=1, description="购买次数")


class PaymentOrderResponse(BaseModel):
    """支付订单响应"""

    id: int
    order_no: str
    amount: int
    quota_count: int
    status: PaymentOrderStatus
    qr_code_url: str
    expires_at: int
    remaining_seconds: int
    created_at: int

    class Config:
        from_attributes = True


class QuotaPriceRequest(BaseModel):
    """计算价格请求"""

    quota_count: int = Field(..., ge=1, description="次数")


class QuotaPriceResponse(BaseModel):
    """价格计算响应"""

    amount: int = Field(..., description="原价（分）")
    quota_count: int = Field(..., description="次数")
    discount: int = Field(..., description="折扣百分比（0-100）")
    final_amount: int = Field(..., description="折后金额（分）")


class WeChatNotificationData(BaseModel):
    """微信通知数据"""

    amount: int = Field(..., description="支付金额（分）")
    transaction_id: str = Field(..., description="微信交易号")
    time_end: str = Field(..., description="支付完成时间")
    # 其他微信返回的字段...


class PaymentOrderDetailResponse(PaymentOrderResponse):
    """支付订单详情响应"""

    transaction_id: Optional[str] = None
    paid_at: Optional[int] = None
