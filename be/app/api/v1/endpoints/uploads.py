"""图片上传API端点"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, DbSession
from app.services.storage_service import storage_service
from app.core.logging import logger

router = APIRouter()

# 支持的图片格式
SUPPORTED_IMAGE_TYPES = {
    'image/jpeg',
    'image/jpg',
    'image/png',
    'image/webp',
}

# 最大文件大小 10MB
MAX_FILE_SIZE = 10 * 1024 * 1024


@router.post("/images", status_code=status.HTTP_201_CREATED)
async def upload_image(
    file: Annotated[UploadFile, File()],
    current_user: CurrentUser,
    db: DbSession,
):
    """上传衣服图片"""

    # 验证文件类型
    if file.content_type not in SUPPORTED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的图片格式，请上传 {', '.join(SUPPORTED_IMAGE_TYPES)} 格式的图片",
        )

    # 读取文件内容
    file_content = await file.read()

    # 验证文件大小
    if len(file_content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"图片大小不能超过 {MAX_FILE_SIZE // (1024 * 1024)}MB",
        )

    if len(file_content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文件内容为空",
        )

    try:
        # 上传到 S3 存储
        image_url = await storage_service.upload_image(
            image_data=file_content,
            content_type=file.content_type,
            user_id=current_user.id,
            image_category='clothing',
        )

        logger.info(f"用户 {current_user.id} 上传图片成功: {image_url}")

        return {
            "url": image_url,
            "filename": file.filename or f"{uuid.uuid4()}.{file.content_type.split('/')[-1]}",
        }

    except Exception as e:
        logger.error(f"图片上传失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="图片上传失败，请重试",
        )


@router.get("/images/recent")
async def get_recent_images(
    current_user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=10)] = 5,
):
    """获取用户最近上传的衣服图片"""

    try:
        images = await storage_service.list_recent_clothing_images(
            user_id=current_user.id,
            limit=limit,
        )

        return {
            "images": images,
            "count": len(images),
        }

    except Exception as e:
        logger.error(f"获取最近图片失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取最近图片失败，请重试",
        )
