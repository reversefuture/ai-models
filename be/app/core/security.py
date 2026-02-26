"""安全相关功能: JWT、密码哈希等"""

import hashlib
from datetime import datetime, timedelta
from typing import Any, Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

# 密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _pre_hash_password(password: str) -> bytes:
    """先用 SHA256 预处理密码，避免 bcrypt 72 字节限制

    bcrypt 有 72 字节的密码长度限制，超过会报错：
    ValueError: password cannot be longer than 72 bytes

    解决方法：先用 SHA256 哈希，结果固定为 64 字符（128 字节的 hex），
    然后取前 72 字节传给 bcrypt。
    """
    return hashlib.sha256(password.encode('utf-8')).hexdigest().encode('utf-8')[:72]


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    pre_hashed = _pre_hash_password(plain_password)
    return pwd_context.verify(pre_hashed, hashed_password)


def get_password_hash(password: str) -> str:
    """获取密码哈希"""
    pre_hashed = _pre_hash_password(password)
    return pwd_context.hash(pre_hashed)


def create_access_token(
    data: dict[str, Any],
    expires_delta: Optional[timedelta] = None,
) -> str:
    """创建JWT访问令牌"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    return encoded_jwt


def decode_access_token(token: str) -> Optional[dict[str, Any]]:
    """解码JWT访问令牌"""
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        return payload
    except JWTError:
        return None
