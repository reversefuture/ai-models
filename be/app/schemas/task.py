"""任务相关的Pydantic模型"""

from datetime import datetime
from typing import Optional, Literal, Any

from pydantic import BaseModel, HttpUrl, field_validator
from app.models.model_provider import ModelProvider


ModelProviderLiteral = Literal["mock", "zhipuai", "ark"]


class TaskCreate(BaseModel):
    """任务创建模型"""

    model_id: int
    provider: ModelProviderLiteral = "mock"
    clothing_image_url: str  # 支持标准URL或data URL格式
    poses: list[str]
    settings: Optional[dict] = None


class TaskResponse(BaseModel):
    """任务响应模型"""

    id: int
    user_id: int
    model_id: int
    provider: ModelProviderLiteral
    clothing_image_url: str
    poses: list[str]
    settings: dict
    status: str
    progress: int
    error_message: Optional[str] = None
    created_at: datetime
    started_at: Optional[int] = None
    completed_at: Optional[int] = None

    @field_validator('provider', mode='before')
    @classmethod
    def convert_provider(cls, v: Any) -> str:
        """Convert ModelProvider enum to string value"""
        if isinstance(v, ModelProvider):
            return v.value
        return v

    class Config:
        from_attributes = True


class TaskResultResponse(BaseModel):
    """任务结果响应"""

    id: int
    task_id: int
    pose: str
    image_url: str
    thumbnail_url: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class TaskWithResults(TaskResponse):
    """带结果的任务响应"""

    results: list[TaskResultResponse] = []
