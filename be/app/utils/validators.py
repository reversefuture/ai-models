"""验证工具函数"""

import re
from typing import Optional


def validate_email_format(email: str) -> bool:
    """验证邮箱格式"""
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return re.match(pattern, email) is not None


def validate_image_url(url: str) -> bool:
    """验证图片URL（支持 HTTP URL 和 data URI）"""
    if not url:
        return False
    # 支持 HTTP/HTTPS URL
    if url.startswith(("http://", "https://")):
        return True
    # 支持 data URI (格式: data:image/xxx;base64,...)
    if url.startswith("data:image/"):
        return True
    return False


def validate_image_type(content_type: str) -> bool:
    """验证图片类型"""
    allowed_types = ["image/jpeg", "image/png", "image/webp"]
    return content_type.lower() in allowed_types


def validate_file_size(size: int, max_size: int = 10485760) -> bool:
    """验证文件大小"""
    return size <= max_size


def sanitize_filename(filename: str) -> str:
    """清理文件名"""
    # 移除危险字符
    filename = re.sub(r'[<>:"/\\|?*]', "", filename)
    # 限制长度
    return filename[:255]
