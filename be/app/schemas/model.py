"""模特相关的Pydantic模型"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, field_validator

from app.utils.validators import validate_image_url


class ModelBase(BaseModel):
    """模特基础模型"""

    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[list[str]] = []


class ModelCreate(ModelBase):
    """模特创建模型"""

    # 同时支持 HTTP URL 和 data URI（使用 str 类型，手动验证）
    image_url: str

    @field_validator('image_url')
    @classmethod
    def validate_image_url_field(cls, v: str) -> str:
        """验证图片URL格式"""
        if not validate_image_url(v):
            raise ValueError('image_url 必须是有效的 HTTP URL 或 data URI (格式: data:image/xxx;base64,...)')
        return v


class ModelUpdate(BaseModel):
    """模特更新模型"""

    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[list[str]] = None
    is_default: Optional[bool] = None


class ModelResponse(ModelBase):
    """模特响应模型"""

    id: int
    image_url: str
    is_default: bool
    quality_score: Optional[float] = None
    resolution: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
