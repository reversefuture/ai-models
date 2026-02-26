"""认证相关API端点 - 使用 Supabase Auth"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, DbSession
from app.core.config import settings
from app.core.logging import logger
from app.core.supabase_client import SupabaseAuthError, get_supabase_client
from app.db.session import get_db
from app.models.user import User
from app.models.quota import Quota
from app.schemas.user import UserResponse, UserWithQuota

router = APIRouter()


@router.post("/sync-supabase-user", status_code=status.HTTP_201_CREATED)
async def sync_supabase_user(
    current_user: CurrentUser,
    db: DbSession,
):
    """同步 Supabase 用户到本地数据库

    前端注册流程：
    1. 前端调用 Supabase SDK 注册用户
    2. 注册成功后，使用返回的 token 调用此接口
    3. 后端根据 token 验证用户身份并创建本地用户记录
    """
    from app.models.user import PlanType

    # current_user 已经通过 JWT 验证，如果本地不存在会自动创建
    # 这里只需要确保配额已创建
    stmt = select(Quota).where(Quota.user_id == current_user.id)
    result = await db.execute(stmt)
    quota = result.scalar_one_or_none()

    if quota is None:
        # 创建默认配额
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
        logger.info(f"为用户 {current_user.id} 创建默认配额")

    return {
        "message": "用户同步成功",
        "user": UserResponse.model_validate(current_user),
        "quota": {
            "used": quota.used_count,
            "limit": quota.limit,
            "remaining": quota.remaining,
        },
    }


@router.post("/login")
async def login():
    """用户登录（已弃用）

    前端应直接使用 Supabase Client SDK 进行登录：
    - 使用 supabase.auth.signInWithPassword() 获取 token
    - 然后调用 /current-user 获取完整用户信息
    """
    raise HTTPException(
        status_code=status.HTTP_410_GONE,
        detail="请使用 Supabase Client SDK 进行登录",
    )


@router.post("/logout")
async def logout():
    """用户登出

    注意：Supabase Auth 的登出主要在前端处理。
    前端应调用 supabase.auth.signOut() 清除本地会话。
    """
    return {"message": "登出成功"}


@router.get("/current-user", response_model=UserWithQuota)
async def get_current_user_info(request: Request, db: DbSession):
    """根据 Supabase token 获取当前用户信息（含配额）

    此端点验证 Supabase JWT token 并返回完整用户信息。
    前端应在用户登录后调用此端点同步用户数据。

    中间件已完成 Token 验证，此处直接使用验证结果。
    """
    logger.info("🎯 进入 get_current_user_info 路由")

    # 从中间件验证的结果获取 user_id
    logger.info(f"检查 request.state: hasattr={hasattr(request.state, 'user')}")

    if not hasattr(request.state, "user") or not request.state.user:
        logger.error("❌ 未找到 request.state.user")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未找到已验证的用户信息",
        )

    logger.info(f"✅ request.state.user 存在: {request.state.user}")

    user_id = request.state.user.get("user_id")
    email = request.state.user.get("email")

    if not user_id:
        logger.error("❌ Token 中缺少用户ID")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token 中缺少用户ID",
        )

    logger.info(f"📋 获取用户信息，user_id: {user_id}, email: {email}")

    # 查询或创建用户
    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    logger.info(f"数据库查询结果（按ID），user: {user}")

    # 如果按 ID 找不到用户，尝试按 email 查询（可能是旧数据）
    if user is None:
        stmt = select(User).where(User.email == email)
        result = await db.execute(stmt)
        user_by_email = result.scalar_one_or_none()

        if user_by_email is not None:
            # 找到了相同 email 但不同 ID 的用户
            # 由于无法直接更新主键（会违反外键约束），需要删除旧记录并创建新记录
            logger.warning(
                f"⚠️ 发现相同 email 但不同 ID 的用户记录，"
                f"旧 ID: {user_by_email.id}, 新 ID: {user_id}，将迁移数据"
            )

            # 保存旧用户的数据
            old_user_data = {
                "name": user_by_email.name,
                "avatar_url": user_by_email.avatar_url,
                "plan_type": user_by_email.plan_type,
                "is_active": user_by_email.is_active,
                "is_verified": user_by_email.is_verified,
            }

            # 删除旧用户（会级联删除 quota 等关联记录）
            await db.delete(user_by_email)
            await db.flush()
            logger.info(f"✅ 已删除旧用户记录: {user_by_email.id}")

            # 创建新用户（使用正确的 Supabase ID）
            from app.models.user import PlanType

            raw_payload = request.state.user.get("raw_payload", {})
            user_metadata = raw_payload.get("user_metadata", {})

            user = User(
                id=user_id,
                email=email,
                name=old_user_data["name"] or user_metadata.get("name") or user_metadata.get("full_name"),
                avatar_url=old_user_data["avatar_url"] or user_metadata.get("avatar_url"),
                plan_type=old_user_data["plan_type"],
                is_active=old_user_data["is_active"],
                is_verified=old_user_data["is_verified"] or (raw_payload.get("email_confirmed_at") is not None),
            )
            db.add(user)
            await db.flush()
            logger.info(f"✅ 已创建新用户记录: {user.id}，数据已迁移")
        else:
            # 真正的新用户，创建记录
            from app.models.user import PlanType

            logger.info(f"用户不存在，创建新用户: {user_id}")

            raw_payload = request.state.user.get("raw_payload", {})
            user_metadata = raw_payload.get("user_metadata", {})

            user = User(
                id=user_id,
                email=email,
                name=user_metadata.get("name") or user_metadata.get("full_name"),
                avatar_url=user_metadata.get("avatar_url"),
                plan_type=PlanType.FREE,
                is_active=True,
                is_verified=raw_payload.get("email_confirmed_at") is not None,
            )
            db.add(user)
            await db.flush()  # 刷新以确保 user.id 可用
            logger.info(f"✅ 用户创建成功: {user.id}")

    # 获取用户配额
    stmt = select(Quota).where(Quota.user_id == user.id)
    result = await db.execute(stmt)
    quota = result.scalar_one_or_none()

    logger.info(f"配额查询结果，quota: {quota}")

    if quota is None:
        # 如果配额不存在，创建默认配额
        logger.info(f"配额不存在，创建默认配额: {user.id}")

        quota = Quota(
            user_id=user.id,
            plan_type=user.plan_type.value,
            used_count=0,
            limit=settings.FREE_TIER_QUOTA,
            reset_at=0,
        )
        db.add(quota)
        await db.commit()
        await db.refresh(quota)
        logger.info(f"✅ 配额创建成功")
    else:
        # 如果只创建了用户，需要 commit
        if user.id not in [u.id for u in db.new]:  # 检查是否是新创建的
            await db.commit()
            await db.refresh(user)
            logger.info(f"✅ 已有配额，提交用户数据")

    logger.info(f"🎉 准备返回用户数据: user_id={user.id}, quota={quota.used_count}/{quota.limit}")

    return UserWithQuota(
        **UserResponse.model_validate(user).model_dump(),
        quota_used=quota.used_count,
        quota_limit=quota.limit,
        quota_remaining=quota.remaining,
    )


@router.post("/sync-user")
async def sync_user_from_supabase(
    current_user: CurrentUser,
    db: DbSession,
):
    """同步 Supabase 用户数据到本地数据库

    当用户在 Supabase 更新了元数据（如头像、昵称）后，
    调用此端点同步到本地 user 表。
    """
    # 获取 Supabase 中的最新用户信息
    supabase = get_supabase_client()
    try:
        # 使用 current_user.id（即 Supabase User ID）
        supabase_user = await supabase.get_user_by_id(current_user.id)

        # 更新本地用户数据
        user_metadata = supabase_user.get("user_metadata", {})
        if name := user_metadata.get("name") or user_metadata.get("full_name"):
            current_user.name = name
        if avatar_url := user_metadata.get("avatar_url"):
            current_user.avatar_url = avatar_url

        await db.commit()
        await db.refresh(current_user)

        return {"message": "用户数据同步成功", "user": UserResponse.model_validate(current_user)}

    except SupabaseAuthError as e:
        logger.error(f"同步用户数据失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"同步失败: {e}",
        )
