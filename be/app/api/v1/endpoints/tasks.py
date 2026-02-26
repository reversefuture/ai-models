"""任务相关API端点"""

import asyncio
import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, DbSession
from app.core.logging import logger
from app.models.model import Model
from app.models.model_provider import ModelProvider
from app.models.quota import Quota
from app.models.task import Task, TaskStatus
from app.models.task_result import TaskResult
from app.schemas.model import ModelResponse
from app.schemas.task import TaskCreate, TaskResponse, TaskResultResponse, TaskWithResults
from app.services.ark_service import get_ark_service
from app.services.web_scraper_service import get_web_scraper_service
from app.services.zhipu_service import generate_prompt, get_zhipu_service

router = APIRouter()

# 模拟生成的结果图片URL
MOCK_RESULT_IMAGES = [
    "https://picsum.photos/seed/result1/600/800",
    "https://picsum.photos/seed/result2/600/800",
    "https://picsum.photos/seed/result3/600/800",
    "https://picsum.photos/seed/result4/600/800",
    "https://picsum.photos/seed/result5/600/800",
    "https://picsum.photos/seed/result6/600/800",
    "https://picsum.photos/seed/result7/600/800",
    "https://picsum.photos/seed/result8/600/800",
]


@router.get("", response_model=list[TaskResponse])
async def list_tasks(
    current_user: CurrentUser,
    db: DbSession,
    skip: int = 0,
    limit: int = 50,
):
    """获取用户的任务列表"""
    stmt = (
        select(Task)
        .where(Task.user_id == current_user.id)
        .order_by(Task.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    tasks = result.scalars().all()
    return [TaskResponse.model_validate(t) for t in tasks]


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_data: TaskCreate,
    current_user: CurrentUser,
    db: DbSession,
):
    """创建新换装任务"""

    # 检查配额
    stmt = select(Quota).where(Quota.user_id == current_user.id)
    result = await db.execute(stmt)
    quota = result.scalar_one_or_none()

    if quota is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="配额不存在，请联系客服",
        )

    if not quota.is_unlimited and quota.remaining < len(task_data.poses):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"配额不足，剩余 {quota.remaining} 次，需要 {len(task_data.poses)} 次",
        )

    # 验证模特是否存在
    stmt = select(Model).where(
        Model.id == task_data.model_id,
        Model.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    model = result.scalar_one_or_none()

    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="模特不存在",
        )

    # 创建任务
    task = Task(
        user_id=current_user.id,
        model_id=task_data.model_id,
        provider=task_data.provider,
        clothing_image_url=str(task_data.clothing_image_url),
        poses=task_data.poses,
        settings=task_data.settings or {},
        status=TaskStatus.PENDING,
        progress=0,
    )

    db.add(task)
    await db.commit()
    await db.refresh(task)

    # 异步处理任务 (根据配置决定使用真实AI还是模拟)
    asyncio.create_task(_process_task(task.id, db))

    return TaskResponse.model_validate(task)


async def _process_task(task_id: int, db: AsyncSession) -> None:
    """处理换装任务"""

    async with async_session_maker() as session:
        # 获取任务
        stmt = select(Task).where(Task.id == task_id)
        result = await session.execute(stmt)
        task = result.scalar_one_or_none()

        if not task:
            logger.warning(f"任务 {task_id} 不存在")
            return

        # 获取模特信息
        stmt = select(Model).where(Model.id == task.model_id)
        result = await session.execute(stmt)
        model = result.scalar_one_or_none()

        if not model:
            logger.error(f"任务 {task_id} 的模特 {task.model_id} 不存在")
            task.status = TaskStatus.FAILED
            await session.commit()
            return

        # 更新任务状态为处理中
        task.status = TaskStatus.PROCESSING
        task.started_at = int(time.time())
        await session.commit()

        try:
            # 根据任务配置的提供商选择处理方式
            if task.provider == ModelProvider.MOCK:
                await _process_mock_images(task, model, session)
            elif task.provider == ModelProvider.ZHIPUAI:
                await _process_zhipuai_images(task, model, session)
            elif task.provider == ModelProvider.ARK:
                await _process_ark_images(task, model, session)
            elif task.provider == ModelProvider.WEB_SCRAPER:
                await _process_web_scraper_images(task, model, session)
            else:
                raise ValueError(f"不支持的提供商: {task.provider}")

            # 扣除配额
            stmt = select(Quota).where(Quota.user_id == task.user_id)
            result = await session.execute(stmt)
            quota = result.scalar_one_or_none()
            if quota and not quota.is_unlimited:
                quota.used_count += len(task.poses)
                await session.commit()

            # 更新任务状态为完成
            task.status = TaskStatus.COMPLETED
            task.progress = 100
            task.completed_at = int(time.time())
            await session.commit()

            logger.info(f"任务 {task_id} 处理完成")

        except Exception as e:
            logger.error(f"任务 {task_id} 处理失败: {e}")
            task.status = TaskStatus.FAILED
            await session.commit()


async def _process_mock_images(
    task: Task,
    model: Model,
    session: AsyncSession,
) -> None:
    """模拟生成图片 (MVP阶段)"""
    # 模拟进度更新
    for i in range(0, 101, 25):
        await asyncio.sleep(0.5)
        task.progress = i
        await session.commit()

    # 创建模拟结果
    for i, pose in enumerate(task.poses):
        result = TaskResult(
            task_id=task.id,
            pose=pose,
            image_url=MOCK_RESULT_IMAGES[i % len(MOCK_RESULT_IMAGES)],
        )
        session.add(result)


async def _process_zhipuai_images(
    task: Task,
    model: Model,
    session: AsyncSession,
) -> None:
    """使用 ZhipuAI 真实生成图片"""
    zhipu_service = get_zhipu_service()

    # 为每个姿势生成图片
    total_poses = len(task.poses)
    for i, pose in enumerate(task.poses):
        # 生成提示词
        prompt = generate_prompt(
            model_image_url=model.image_url,
            cloth_image_url=task.clothing_image_url,
            pose=pose,
        )

        # 调用 ZhipuAI 生成图片
        try:
            image_url = await zhipu_service.generate_image(prompt=prompt)

            # 保存结果
            result = TaskResult(
                task_id=task.id,
                pose=pose,
                image_url=image_url,
            )
            session.add(result)

            # 更新进度
            progress = int((i + 1) / total_poses * 100)
            task.progress = progress
            await session.commit()

            logger.info(f"任务 {task.id} 姿势 {pose} 生成完成: {image_url}")

        except Exception as e:
            logger.error(f"任务 {task.id} 姿势 {pose} 生成失败: {e}")
            raise


async def _process_ark_images(
    task: Task,
    model: Model,
    session: AsyncSession,
) -> None:
    """使用 Ark (Doubao) 真实生成图片（支持图生图）"""
    ark_service = get_ark_service()

    # 为每个姿势生成图片
    total_poses = len(task.poses)
    for i, pose in enumerate(task.poses):
        try:
            # 调用 Ark 图生图 API（传入模特图片和服装图片）
            image_url = await ark_service.generate_tryon_image(
                model_image_url=model.image_url,
                cloth_image_url=task.clothing_image_url,
                pose=pose,
                size="2K",
            )

            # 保存结果
            result = TaskResult(
                task_id=task.id,
                pose=pose,
                image_url=image_url,
            )
            session.add(result)

            # 更新进度
            progress = int((i + 1) / total_poses * 100)
            task.progress = progress
            await session.commit()

            logger.info(f"任务 {task.id} 姿势 {pose} 生成完成: {image_url}")

        except Exception as e:
            logger.error(f"任务 {task.id} 姿势 {pose} 生成失败: {e}")
            raise


async def _process_web_scraper_images(
    task: Task,
    model: Model,
    session: AsyncSession,
) -> None:
    """使用 Web爬虫 自动化生成图片"""
    scraper_service = get_web_scraper_service()

    # 为每个姿势生成图片
    total_poses = len(task.poses)
    for i, pose in enumerate(task.poses):
        try:
            # 使用爬虫服务生成图片
            # 组合模特图片和服装图片作为参考
            image_url = await scraper_service.generate_image(
                image_url=task.clothing_image_url,
                prompt=f"以图中的模特为基础，保持模特的真实面部特征和体态，参考{pose}姿势，将服装自然地穿在模特身上。服装需完整还原原商品的版型、面料质感、颜色和细节。整体画面风格为淘宝商业摄影风，背景为浅灰色摄影棚背景，光线为柔和棚拍光。",
            )

            # 保存结果
            result = TaskResult(
                task_id=task.id,
                pose=pose,
                image_url=image_url,
            )
            session.add(result)

            # 更新进度
            progress = int((i + 1) / total_poses * 100)
            task.progress = progress
            await session.commit()

            logger.info(f"任务 {task.id} 姿势 {pose} 生成完成: {image_url}")

        except Exception as e:
            logger.error(f"任务 {task.id} 姿势 {pose} 生成失败: {e}")
            raise


@router.get("/{task_id}", response_model=TaskWithResults)
async def get_task(
    task_id: int,
    current_user: CurrentUser,
    db: DbSession,
):
    """获取指定任务信息"""
    stmt = select(Task).where(
        Task.id == task_id,
        Task.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在",
        )

    # 获取任务结果
    stmt = select(TaskResult).where(TaskResult.task_id == task.id)
    result = await db.execute(stmt)
    task_results = result.scalars().all()

    return TaskWithResults(
        **TaskResponse.model_validate(task).model_dump(),
        results=[TaskResultResponse.model_validate(r) for r in task_results],
    )


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    current_user: CurrentUser,
    db: DbSession,
):
    """删除任务"""
    stmt = select(Task).where(
        Task.id == task_id,
        Task.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在",
        )

    await db.delete(task)
    await db.commit()

    return None


# 导入需要的模块
from app.db.session import async_session_maker
