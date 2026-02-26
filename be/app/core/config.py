"""应用配置管理"""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

# 获取项目根目录（app目录的父目录）
BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """应用配置"""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # 应用信息
    APP_NAME: str = ""
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"

    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # 数据库配置
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/taobao_virtual_studio"
    DATABASE_ECHO: bool = False

    # Redis配置
    REDIS_URL: str = "redis://localhost:6379/0"

    # JWT认证配置
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080  # 7天

    # Supabase配置
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""

    # S3 兼容存储配置 (支持 Cloudflare R2, AWS S3, MinIO 等)
    S3_BUCKET_NAME: str = "taobao-virtual-studio"
    S3_ENDPOINT_URL: str = ""  # S3 兼容端点，如：https://<account_id>.r2.cloudflarestorage.com
    S3_ACCESS_KEY_ID: str = ""  # AWS Access Key ID 或 S3 兼容的 Access Key
    S3_SECRET_ACCESS_KEY: str = ""  # AWS Secret Access Key 或 S3 兼容的 Secret Key
    S3_PUBLIC_URL: str = ""  # 公开访问的基础 URL（可选，用于自定义域名）
    S3_REGION: str = "auto"  # AWS 区域（S3 兼容服务通常使用 auto）

    # Celery配置
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    # CORS配置
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    # 文件上传配置
    MAX_UPLOAD_SIZE: int = 10485760  # 10MB
    ALLOWED_IMAGE_TYPES: List[str] = ["image/jpeg", "image/png", "image/webp"]

    # 配额配置
    FREE_TIER_QUOTA: int = 10
    BASIC_TIER_QUOTA: int = 100
    PRO_TIER_QUOTA: int = -1  # 无限

    # AI推理配置
    AI_MOCK_MODE: bool = True
    AI_INFERENCE_TIMEOUT: int = 300

    # ZhipuAI API配置
    ZHIPUAI_API_KEY: str = ""

    # Ark (Doubao) API配置
    ARK_API_KEY: str = ""

    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/app.log"

    # 监控配置
    SENTRY_DSN: str = ""
    PROMETHEUS_ENABLED: bool = True

    # 支付配置（手动确认支付模式）
    PAYMENT_QR_CODE_URL: str = ""  # 个人收款码图片URL
    PAYMENT_CONTACT_INFO: str = ""  # 支付完成后请联系的联系方式（如微信号）

    # 订单配置
    ORDER_EXPIRE_MINUTES: int = 15  # 订单过期时间（分钟）
    ORDER_CLEANUP_INTERVAL_MINUTES: int = 30  # 订单清理间隔（分钟）

    @property
    def is_production(self) -> bool:
        """是否为生产环境"""
        return self.ENVIRONMENT == "production"

    @property
    def is_development(self) -> bool:
        """是否为开发环境"""
        return self.ENVIRONMENT == "development"


@lru_cache
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()


# 全局配置实例
settings = get_settings()
