"""统一的 Authorization 认证中间件"""

from typing import Callable
from datetime import datetime

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import jwt
from jwt import PyJWKClient

from app.core.logging import logger
from app.core.config import settings


class AuthMiddleware(BaseHTTPMiddleware):
    """
    统一的认证中间件

    自动校验所有请求的 Authorization 头和 Supabase JWT Token，除了白名单中的路径。
    支持 Supabase 现代 JWKS (JSON Web Key Set) 验证方式。
    """

    # 不需要认证的路径白名单
    WHITELIST_PATHS = {
        "/",
        "/health",
        "/docs",
        "/redoc",
        "/openapi.json",
        "/api/v1/auth/login",
        "/api/v1/auth/register",
    }

    # 不需要认证的路径前缀
    WHITELIST_PREFIXES = (
        "/docs",
        "/redoc",
        "/openapi.json",
        "/static",
    )

    def __init__(self, app):
        """初始化中间件"""
        super().__init__(app)
        # 初始化 JWKS 客户端（用于获取 Supabase 公钥）
        self._jwks_client = None
        self._use_legacy_jwt = False  # 是否使用旧版对称密钥验证

        # 判断使用哪种验证方式
        if settings.SUPABASE_URL:
            # 优先使用现代 JWKS 方式
            jwks_url = f"{settings.SUPABASE_URL}/auth/v1/.well-known/jwks.json?apikey={settings.SUPABASE_JWT_SECRET}"
            try:
                self._jwks_client = PyJWKClient(
                    jwks_url,
                    cache_keys=True,  # 缓存公钥
                    lifespan=3600  # 缓存 1 小时
                )
                logger.info(f"已启用 JWKS 验证模式: {jwks_url}")
            except Exception as e:
                logger.warning(f"JWKS 客户端初始化失败，将使用 legacy JWT_SECRET: {e}")
                self._use_legacy_jwt = True
        else:
            # 没有配置 SUPABASE_URL，使用旧版对称密钥
            self._use_legacy_jwt = True
            logger.info("未配置 SUPABASE_URL，使用 legacy JWT_SECRET 验证模式")

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """处理请求"""

        # 检查是否在白名单中
        if self._is_whitelisted(request.url.path):
            return await call_next(request)

        # CORS 预检请求（OPTIONS）直接放行
        if request.method == "OPTIONS":
            return await call_next(request)

        # 检查 Authorization 头
        auth_header = request.headers.get("Authorization")
        print(">> auth_header: ", auth_header)
        if not auth_header:
            logger.warning(f"缺少 Authorization 头: {request.method} {request.url.path}")
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={
                    "detail": "缺少认证信息，格式应为: Bearer <token>",
                    "error": "MISSING_AUTHORIZATION_HEADER",
                },
            )

        # 验证 Bearer token 格式
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            logger.warning(f"无效的 Authorization 格式: {auth_header[:20]}...")
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={
                    "detail": "无效的认证格式，正确格式: Bearer <token>",
                    "error": "INVALID_AUTHORIZATION_FORMAT",
                },
            )

        # 提取 token
        token = parts[1]

        if not token:
            logger.warning("Authorization 头中的 token 为空")
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={
                    "detail": "认证 token 为空",
                    "error": "EMPTY_TOKEN",
                },
            )

        # 验证 Supabase JWT Token
        try:
            if self._use_legacy_jwt or not self._jwks_client:
                # 方式 1: 使用 legacy JWT_SECRET (HS256 对称密钥)
                payload = self._verify_with_secret(token)
                logger.info("✅ 使用 legacy 模式验证成功")
            else:
                # 方式 2: 使用现代 JWKS (RS256 非对称公钥)
                payload = self._verify_with_jwks(token)
                logger.info("✅ 使用 JWKS 模式验证成功")

            # 将解析后的用户信息挂载到 request.state，供后续接口使用
            logger.info(f"准备设置 request.state.user，payload: {payload}")

            request.state.user = {
                "user_id": payload.get("sub"),  # Supabase 用户唯一 ID
                "email": payload.get("email"),  # 用户邮箱
                "role": payload.get("role", "authenticated"),  # 用户角色
                "expires_at": datetime.fromtimestamp(payload.get("exp")) if payload.get("exp") else None,
                "raw_payload": payload,
            }

            logger.info(f"✅ Token 验证成功，用户: {request.state.user['user_id']}, 准备继续处理请求")

        except jwt.ExpiredSignatureError:
            logger.warning(f"Token 已过期: {request.method} {request.url.path}")
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={
                    "detail": "Token 已过期，请重新登录",
                    "error": "TOKEN_EXPIRED",
                },
            )

        except jwt.InvalidTokenError as e:
            logger.warning(f"Token 验证失败: {str(e)} - {request.method} {request.url.path}")
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={
                    "detail": f"Token 验证失败: {str(e)}",
                    "error": "INVALID_TOKEN",
                },
            )

        except Exception as e:
            logger.error(f"❌ Token 验证时发生未知错误: {str(e)}", exc_info=True)
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "detail": "服务器内部错误",
                    "error": "INTERNAL_SERVER_ERROR",
                },
            )

        # Token 验证通过，继续处理请求
        logger.info(f"🚀 中间件验证通过，调用 call_next 继续处理请求: {request.method} {request.url.path}")
        response = await call_next(request)
        logger.info(f"📤 请求处理完成，状态码: {response.status_code}")
        return response

    def _verify_with_secret(self, token: str) -> dict:
        """使用 legacy JWT_SECRET 验证 Token (HS256)"""
        jwt_secret = settings.SUPABASE_SERVICE_ROLE_KEY or settings.SECRET_KEY

        if not jwt_secret:
            raise ValueError("未配置 JWT_SECRET 或 SUPABASE_SERVICE_ROLE_KEY")

        payload = jwt.decode(
            token,
            jwt_secret,
            algorithms=["HS256"],  # Supabase legacy 使用 HS256
            audience="authenticated",  # Supabase 的 audience 字段
            options={
                "verify_exp": True,  # 校验过期时间
                "verify_iat": True,  # 校验签发时间
                "verify_nbf": True,  # 校验生效时间
                "verify_signature": True,  # 校验签名
                "require": ["exp", "iat", "sub", "aud"],  # 必需字段
            }
        )
        return payload

    def _verify_with_jwks(self, token: str) -> dict:
        """使用 JWKS 公钥验证 Token (RS256/现代方式)"""
        if not self._jwks_client:
            raise ValueError("JWKS 客户端未初始化")

        # 从 JWKS 端点获取签名密钥
        signing_key = self._jwks_client.get_signing_key_from_jwt(token)
        print(">> signing_key: ", signing_key)
        # 使用公钥验证 Token
        payload = jwt.decode(
            token,
            signing_key.key,  # 使用从 JWKS 获取的公钥
            algorithms=["RS256", "ES256"],  # Supabase 现代项目通常用 RS256
            audience="authenticated",  # Supabase 的 audience 字段
            options={
                "verify_exp": True,  # 校验过期时间
                "verify_iat": True,  # 校验签发时间
                "verify_nbf": True,  # 校验生效时间
                "verify_signature": True,  # 校验签名
                "require": ["exp", "iat", "sub", "aud"],  # 必需字段
            }
        )
        print(">> payload: ", payload)
        return payload

    def _is_whitelisted(self, path: str) -> bool:
        """检查路径是否在白名单中

        Args:
            path: 请求路径

        Returns:
            是否在白名单中
        """
        # 精确匹配
        if path in self.WHITELIST_PATHS:
            return True

        # 前缀匹配
        for prefix in self.WHITELIST_PREFIXES:
            if path.startswith(prefix):
                return True

        return False
