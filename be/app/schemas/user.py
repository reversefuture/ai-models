"""用户相关的Pydantic模型"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class UserBase(BaseModel):
    """用户基础模型"""

    email: EmailStr
    name: Optional[str] = None


class UserCreate(UserBase):
    """用户创建模型"""

    password: str = Field(..., min_length=8, max_length=100)


class UserUpdate(BaseModel):
    """用户更新模型"""

    name: Optional[str] = None
    avatar_url: Optional[str] = None


class UserLogin(BaseModel):
    """用户登录模型"""

    email: EmailStr
    password: str


class UserResponse(UserBase):
    """用户响应模型"""

    id: str  # 使用 str 以支持 Supabase UUID
    avatar_url: Optional[str] = None
    plan_type: str
    is_active: bool
    is_verified: bool
    created_at: datetime

    class Config:
        from_attributes = True


class UserWithQuota(UserResponse):
    """带配额信息的用户响应"""

    quota_used: int
    quota_limit: int
    quota_remaining: int


class Token(BaseModel):
    """Token响应"""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse
