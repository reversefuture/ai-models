"""配额服务"""

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.quota import Quota
from app.models.user import User


class QuotaService:
    """配额管理服务"""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_quota(self, user_id: int) -> Optional[Quota]:
        """获取用户配额"""
        stmt = select(Quota).where(Quota.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_or_create_quota(self, user_id: int, plan_type: str = "free") -> Quota:
        """获取或创建用户配额"""
        quota = await self.get_quota(user_id)
        if quota is None:
            # 根据计划类型获取默认配额
            limit = self._get_default_quota_limit(plan_type)
            quota = Quota(
                user_id=user_id,
                plan_type=plan_type,
                used_count=0,
                limit=limit,
                reset_at=0,
            )
            self.db.add(quota)
            await self.db.commit()
            await self.db.refresh(quota)
        return quota

    async def add_quota(self, user_id: int, count: int) -> Quota:
        """增加用户配额

        Args:
            user_id: 用户ID
            count: 增加的次数

        Returns:
            更新后的配额对象
        """
        quota = await self.get_or_create_quota(user_id)
        quota.limit += count
        await self.db.commit()
        await self.db.refresh(quota)
        return quota

    async def check_quota(self, user_id: int, required: int) -> tuple[bool, Quota]:
        """检查配额是否足够

        Args:
            user_id: 用户ID
            required: 需要的次数

        Returns:
            (是否足够, 配额对象)
        """
        quota = await self.get_or_create_quota(user_id)
        if quota.is_unlimited:
            return True, quota
        is_enough = quota.remaining >= required
        return is_enough, quota

    async def use_quota(self, user_id: int, count: int) -> Quota:
        """使用配额

        Args:
            user_id: 用户ID
            count: 使用的次数

        Returns:
            更新后的配额对象
        """
        quota = await self.get_or_create_quota(user_id)
        if not quota.is_unlimited:
            quota.used_count += count
            await self.db.commit()
            await self.db.refresh(quota)
        return quota

    def _get_default_quota_limit(self, plan_type: str) -> int:
        """根据计划类型获取默认配额限制"""
        plan_type = plan_type.lower()
        if plan_type == "free":
            return settings.FREE_TIER_QUOTA
        elif plan_type == "basic":
            return settings.BASIC_TIER_QUOTA
        elif plan_type == "pro":
            return settings.PRO_TIER_QUOTA
        return settings.FREE_TIER_QUOTA
