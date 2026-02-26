"""用户相关API端点"""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, DbSession
from app.models.quota import Quota
from app.models.user import User
from app.schemas.user import UserResponse, UserWithQuota

router = APIRouter()


@router.get("/me", response_model=UserWithQuota)
async def get_current_user_info(
    current_user: CurrentUser,
    db: DbSession,
):
    """获取当前用户信息"""

    # 获取用户配额
    stmt = Select(Quota).where(Quota.user_id == current_user.id)
    result = await db.execute(stmt)
    quota = result.scalar_one_or_none()

    if quota is None:
        # 如果配额不存在，创建默认配额
        from app.core.config import settings
        from app.models.user import PlanType

        quota = Quota(
            user_id=current_user.id,
            plan_type=current_user.plan_type.value,
            used_count=0,
            limit=settings.FREE_TIER_QUOTA,
            reset_at=0,
        )
        db.add(quota)
        await db.commit()
        await db.refresh(quota)

    return UserWithQuota(
        **UserResponse.model_validate(current_user).model_dump(),
        quota_used=quota.used_count,
        quota_limit=quota.limit,
        quota_remaining=quota.remaining,
    )


@router.patch("/me")
async def update_current_user(
    user_update: dict,
    current_user: CurrentUser,
    db: DbSession,
):
    """更新当前用户信息"""
    for field, value in user_update.items():
        if hasattr(current_user, field) and value is not None:
            setattr(current_user, field, value)

    await db.commit()
    await db.refresh(current_user)

    return UserResponse.model_validate(current_user)
