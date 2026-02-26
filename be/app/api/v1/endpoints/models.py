"""模特管理相关API端点"""

import base64
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy import Select, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, DbSession
from app.models.model import Model
from app.schemas.model import ModelCreate, ModelResponse, ModelUpdate
from app.services.storage_service import storage_service

router = APIRouter()


@router.get("", response_model=list[ModelResponse])
async def list_models(
    current_user: CurrentUser,
    db: DbSession,
    skip: int = 0,
    limit: int = 50,
):
    """获取用户的模特列表"""
    stmt = (
        select(Model)
        .where(Model.user_id == current_user.id)
        .order_by(Model.is_default.desc(), Model.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    models = result.scalars().all()
    return [ModelResponse.model_validate(m) for m in models]


@router.post("/upload-image", response_model=dict[str, str])
async def upload_model_image(
    current_user: CurrentUser,
    file: UploadFile = File(...),
):
    """
    上传模特图片到R2存储

    返回图片的公开URL
    """
    # 验证文件类型
    if file.content_type not in ["image/jpeg", "image/png", "image/webp"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不支持的图片格式，仅支持 JPG、PNG、WebP"
        )

    # 读取文件数据
    file_data = await file.read()

    # 检查文件大小（10MB限制）
    if len(file_data) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="图片大小不能超过10MB"
        )

    try:
        # 上传到S3兼容存储
        image_url = await storage_service.upload_image(
            image_data=file_data,
            content_type=file.content_type,
            user_id=current_user.id,
            image_category='model'
        )

        return {"url": image_url}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"图片上传失败: {str(e)}"
        )


@router.post("", response_model=ModelResponse, status_code=status.HTTP_201_CREATED)
async def create_model(
    model_data: ModelCreate,
    current_user: CurrentUser,
    db: DbSession,
):
    """创建新模特"""
    # 如果设置为默认模特，取消其他模特的默认状态
    if model_data.tags and "default" in model_data.tags:
        stmt = select(Model).where(
            Model.user_id == current_user.id,
            Model.is_default == True,
        )
        result = await db.execute(stmt)
        default_models = result.scalars().all()
        for model in default_models:
            model.is_default = False

    # 如果提供的是base64图片数据，先上传到S3兼容存储
    image_url = str(model_data.image_url)
    if image_url.startswith('data:image'):
        # 解析base64图片
        header, encoded = image_url.split(',', 1)
        file_format = header.split('/')[1].split(';')[0]  # jpeg, png, webp
        file_data = base64.b64decode(encoded)

        # 上传到S3兼容存储
        content_type = header.split(':')[1].split(';')[0]
        image_url = await storage_service.upload_image(
            image_data=file_data,
            content_type=content_type,
            user_id=current_user.id,
            image_category='model'
        )

    # 创建新模特
    new_model = Model(
        user_id=current_user.id,
        name=model_data.name,
        description=model_data.description,
        image_url=image_url,
        category=model_data.category,
        tags=model_data.tags,
        is_default=False,
    )

    db.add(new_model)
    await db.commit()
    await db.refresh(new_model)

    return ModelResponse.model_validate(new_model)


@router.get("/{model_id}", response_model=ModelResponse)
async def get_model(
    model_id: int,
    current_user: CurrentUser,
    db: DbSession,
):
    """获取指定模特信息"""
    stmt = select(Model).where(
        Model.id == model_id,
        Model.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    model = result.scalar_one_or_none()

    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="模特不存在",
        )

    return ModelResponse.model_validate(model)


@router.patch("/{model_id}", response_model=ModelResponse)
async def update_model(
    model_id: int,
    model_update: ModelUpdate,
    current_user: CurrentUser,
    db: DbSession,
):
    """更新模特信息"""
    stmt = select(Model).where(
        Model.id == model_id,
        Model.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    model = result.scalar_one_or_none()

    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="模特不存在",
        )

    # 如果设置为默认模特，取消其他模特的默认状态
    if model_update.is_default is True:
        stmt = select(Model).where(
            Model.user_id == current_user.id,
            Model.id != model_id,
            Model.is_default == True,
        )
        result = await db.execute(stmt)
        default_models = result.scalars().all()
        for m in default_models:
            m.is_default = False

    # 更新字段
    for field, value in model_update.model_dump(exclude_unset=True).items():
        setattr(model, field, value)

    await db.commit()
    await db.refresh(model)

    return ModelResponse.model_validate(model)


@router.delete("/{model_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_model(
    model_id: int,
    current_user: CurrentUser,
    db: DbSession,
):
    """删除模特"""
    stmt = select(Model).where(
        Model.id == model_id,
        Model.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    model = result.scalar_one_or_none()

    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="模特不存在",
        )

    # 可选：从S3兼容存储删除图片文件
    # try:
    #     if model.image_url:
    #         # 从URL提取key
    #         key = model.image_url.split('/')[-1]
    #         await storage_service.delete_file(f"models/{current_user.id}/{key}")
    # except Exception as e:
    #     pass  # 记录错误但不阻止删除操作

    await db.delete(model)
    await db.commit()

    return None
