"""API依赖注入"""

from typing import Annotated, Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.core.supabase_client import SupabaseAuthError, get_supabase_client
from app.db.session import get_db
from app.models.user import User

security = HTTPBearer()


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """获取当前登录用户（使用中间件已验证的 Supabase Auth 信息）

    优先使用中间件已验证的用户信息，避免重复验证 Token。
    如果中间件验证失败，会在此之前返回 401，不会到达这里。
    """
    # 优先使用中间件已验证的用户信息
    print(">> request.state: ", request.state)
    if hasattr(request.state, "user") and request.state.user:
        middleware_user_info = request.state.user
        supabase_user_id = middleware_user_info.get("user_id")

        logger.info(f"✅ 使用中间件验证结果，用户ID: {supabase_user_id}")

        if not supabase_user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="无效的认证凭据",
            )

        # 从自定义 user 表中查找用户（通过 id 字段，即 Supabase User ID）
        stmt = select(User).where(User.id == supabase_user_id)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()

        # 如果用户不存在，从中间件的 payload 创建用户
        if user is None:
            # 构造 supabase_user 格式用于创建用户
            supabase_user = {
                "id": middleware_user_info.get("user_id"),
                "email": middleware_user_info.get("email"),
                "user_metadata": middleware_user_info.get("raw_payload", {}).get("user_metadata", {}),
                "email_confirmed_at": middleware_user_info.get("raw_payload", {}).get("email_confirmed_at"),
            }
            user = await _create_user_from_supabase(supabase_user, db)

        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户不存在",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="用户已被禁用",
            )

        return user

    # 如果中间件没有验证（不应该发生），回退到旧逻辑
    logger.warning("⚠️ 中间件未验证用户，使用备用验证逻辑")
    token = credentials.credentials

    # 使用 Supabase 验证 token
    supabase = get_supabase_client()
    try:
        supabase_user = await supabase.verify_token(token, use_service_role=True)
    except SupabaseAuthError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )

    # Supabase 返回的 user_id 是 UUID 字符串
    supabase_user_id = supabase_user.get("id")
    if not supabase_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的认证凭据",
        )

    # 从自定义 user 表中查找用户（通过 id 字段，即 Supabase User ID）
    stmt = select(User).where(User.id == supabase_user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    # 如果用户不存在，自动创建（支持首次登录自动创建用户记录）
    if user is None:
        user = await _create_user_from_supabase(supabase_user, db)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户已被禁用",
        )

    return user


async def _create_user_from_supabase(
    supabase_user: dict,
    db: AsyncSession,
) -> Optional[User]:
    """从 Supabase 用户信息创建本地用户记录

    Args:
        supabase_user: Supabase 返回的用户信息
        db: 数据库会话

    Returns:
        创建的用户对象，如果创建失败则返回 None
    """
    from app.models.quota import Quota
    from app.models.user import PlanType

    try:
        # 提取用户信息
        user_id = supabase_user.get("id")
        email = supabase_user.get("email")
        user_metadata = supabase_user.get("user_metadata", {})

        if not user_id or not email:
            return None

        # 创建本地用户记录，使用 Supabase User ID 作为主键
        user = User(
            id=user_id,  # 使用 Supabase Auth 返回的 ID
            email=email,
            name=user_metadata.get("name") or user_metadata.get("full_name"),
            avatar_url=user_metadata.get("avatar_url"),
            plan_type=PlanType.FREE,
            is_active=True,
            is_verified=supabase_user.get("email_confirmed_at") is not None,
        )

        db.add(user)
        await db.flush()  # 刷新以确保 user.id 可用

        # 创建默认配额
        quota = Quota(
            user_id=user.id,  # 使用 Supabase User ID
            plan_type=PlanType.FREE.value,
            used_count=0,
            limit=10,  # 免费用户 10 次
            reset_at=0,
        )
        db.add(quota)

        await db.commit()
        await db.refresh(user)

        return user

    except Exception as e:
        await db.rollback()
        return None


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """获取当前活跃用户"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户已被禁用",
        )
    return current_user


async def get_optional_user(
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(HTTPBearer(auto_error=False))],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Optional[User]:
    """获取可选的当前用户（用于不需要认证的端点）"""
    if credentials is None:
        return None

    try:
        return await get_current_user(credentials, db)
    except HTTPException:
        return None


# 类型别名
CurrentUser = Annotated[User, Depends(get_current_active_user)]
DbSession = Annotated[AsyncSession, Depends(get_db)]
OptionalCurrentUser = Annotated[Optional[User], Depends(get_optional_user)]
