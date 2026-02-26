"""订阅相关的Pydantic模型"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class SubscriptionBase(BaseModel):
    """订阅基础模型"""

    plan_type: str


class SubscriptionCreate(SubscriptionBase):
    """订阅创建模型"""

    payment_method: Optional[str] = None
    auto_renew: bool = False


class SubscriptionResponse(SubscriptionBase):
    """订阅响应模型"""

    id: int
    user_id: int
    status: str
    expires_at: Optional[int] = None
    payment_method: Optional[str] = None
    transaction_id: Optional[str] = None
    auto_renew: bool
    created_at: datetime

    class Config:
        from_attributes = True


class QuotaResponse(BaseModel):
    """配额响应"""

    id: int
    user_id: int
    plan_type: str
    used_count: int
    limit: int
    remaining: int
    is_unlimited: bool
    reset_at: int

    class Config:
        from_attributes = True
