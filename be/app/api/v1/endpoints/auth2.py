"""认证相关API端点"""

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import DbSession
from app.core.config import settings
from app.core.security import create_access_token, get_password_hash, verify_password
from app.models.user import PlanType, User
from app.schemas.user import Token, UserCreate, UserLogin, UserResponse
from app.utils.validators import validate_email_format

router = APIRouter()


@router.post("/register2", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate, db: DbSession):
    """用户注册"""
    # 验证邮箱格式
    if not validate_email_format(user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="邮箱格式不正确",
        )

    # 检查邮箱是否已存在
    stmt = Select(User).where(User.email == user_data.email)
    result = await db.execute(stmt)
    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该邮箱已被注册",
        )

    # 创建新用户
    user = User(
        email=user_data.email,
        name=user_data.name,
        password_hash=get_password_hash(user_data.password),
        plan_type=PlanType.FREE,
    )

    db.add(user)
    await db.commit()
    await db.refresh(user)

    # 创建用户配额
    from app.models.quota import Quota

    quota = Quota(
        user_id=user.id,
        plan_type=PlanType.FREE.value,
        used_count=0,
        limit=settings.FREE_TIER_QUOTA,
        reset_at=0,  # TODO: 设置正确的重置时间
    )
    db.add(quota)
    await db.commit()

    # 生成访问令牌
    access_token = create_access_token(
        data={"sub": str(user.id), "email": user.email},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )

    return Token(
        access_token=access_token,
        user=UserResponse.model_validate(user),
    )


@router.post("/login2", response_model=Token)
async def login(login_data: UserLogin, db: DbSession):
    """用户登录"""
    # 查找用户
    stmt = Select(User).where(User.email == login_data.email)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="邮箱或密码错误",
        )

    # 验证密码
    if not verify_password(login_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="邮箱或密码错误",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="账号已被禁用",
        )

    # 生成访问令牌
    access_token = create_access_token(
        data={"sub": str(user.id), "email": user.email},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )

    return Token(
        access_token=access_token,
        user=UserResponse.model_validate(user),
    )


@router.post("/logout2")
async def logout():
    """用户登出"""
    # JWT是无状态的，登出主要在前端处理（删除token）
    # 这里可以添加token黑名单逻辑
    return {"message": "登出成功"}
