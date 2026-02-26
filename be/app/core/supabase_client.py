"""Supabase 客户端模块"""

from typing import Optional

import httpx
from app.core.logging import logger
from app.core.config import settings


class SupabaseAuthError(Exception):
    """Supabase 认证错误"""
    pass


class SupabaseClient:
    """Supabase 客户端封装"""

    def __init__(
        self,
        url: str | None = None,
        anon_key: str | None = None,
        service_role_key: str | None = None,
    ):
        """初始化 Supabase 客户端

        Args:
            url: Supabase 项目 URL
            anon_key: Supabase 匿名密钥（anon key）
            service_role_key: Supabase 服务角色密钥（service role key）
        """
        self.url = url or settings.SUPABASE_URL
        self.anon_key = anon_key or settings.SUPABASE_ANON_KEY
        self.service_role_key = service_role_key or settings.SUPABASE_SERVICE_ROLE_KEY

        if not self.url:
            raise ValueError("SUPABASE_URL 未配置")

        if not self.anon_key:
            raise ValueError("SUPABASE_ANON_KEY 未配置")

        if not self.service_role_key:
            raise ValueError("SUPABASE_SERVICE_ROLE_KEY 未配置")

        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        """异步上下文管理器入口"""
        self._client = httpx.AsyncClient(
            base_url=self.url,
            headers={
                "apikey": self.anon_key,
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        if self._client:
            await self._client.aclose()

    async def verify_token(
        self,
        token: str,
        use_service_role: bool = False,
    ) -> dict:
        """验证 Supabase JWT token 并返回用户信息

        Args:
            token: Supabase JWT token
            use_service_role: 是否使用 service role key 进行验证

        Returns:
            用户信息字典

        Raises:
            SupabaseAuthError: token 验证失败
        """
        headers = {
            "Authorization": f"Bearer {token}",
            "apikey": self.service_role_key if use_service_role else self.anon_key,
        }

        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{self.url}/auth/v1/user",
                    headers=headers,
                )

                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 401:
                    raise SupabaseAuthError("Token 无效或已过期")
                else:
                    logger.error(f"Supabase token 验证失败: {response.status_code} - {response.text}")
                    raise SupabaseAuthError(f"Token 验证失败: {response.status_code}")

            except httpx.HTTPError as e:
                logger.error(f"Supabase HTTP 请求失败: {e}")
                raise SupabaseAuthError(f"HTTP 请求失败: {e}") from e

    async def get_user_by_id(
        self,
        user_id: str,
        use_service_role: bool = True,
    ) -> dict:
        """通过用户 ID 获取用户信息（使用 Admin API）

        Args:
            user_id: Supabase 用户 ID (UUID)
            use_service_role: 是否使用 service role key

        Returns:
            用户信息字典

        Raises:
            SupabaseAuthError: 获取用户失败
        """
        headers = {
            "Authorization": f"Bearer {self.service_role_key if use_service_role else self.anon_key}",
            "apikey": self.service_role_key if use_service_role else self.anon_key,
        }

        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{self.url}/auth/v1/admin/users/{user_id}",
                    headers=headers,
                )

                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 404:
                    raise SupabaseAuthError(f"用户不存在: {user_id}")
                else:
                    logger.error(f"获取用户失败: {response.status_code} - {response.text}")
                    raise SupabaseAuthError(f"获取用户失败: {response.status_code}")

            except httpx.HTTPError as e:
                logger.error(f"Supabase HTTP 请求失败: {e}")
                raise SupabaseAuthError(f"HTTP 请求失败: {e}") from e

    async def create_user(
        self,
        email: str,
        password: str,
        user_metadata: dict | None = None,
        email_confirm: bool = True,
    ) -> dict:
        """创建新用户（使用 Admin API）

        Args:
            email: 用户邮箱
            password: 用户密码
            user_metadata: 用户元数据
            email_confirm: 是否自动确认邮箱

        Returns:
            创建的用户信息

        Raises:
            SupabaseAuthError: 创建用户失败
        """
        headers = {
            "Authorization": f"Bearer {self.service_role_key}",
            "apikey": self.service_role_key,
        }

        payload = {
            "email": email,
            "password": password,
            "email_confirm": email_confirm,
        }

        if user_metadata:
            payload["user_metadata"] = user_metadata

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.url}/auth/v1/admin/users",
                    headers=headers,
                    json=payload,
                )

                if response.status_code in (200, 201):
                    return response.json()
                elif response.status_code == 400:
                    error_detail = response.json().get("message", "请求参数错误")
                    raise SupabaseAuthError(f"创建用户失败: {error_detail}")
                elif response.status_code == 409:
                    raise SupabaseAuthError(f"用户已存在: {email}")
                else:
                    logger.error(f"创建用户失败: {response.status_code} - {response.text}")
                    raise SupabaseAuthError(f"创建用户失败: {response.status_code}")

            except httpx.HTTPError as e:
                logger.error(f"Supabase HTTP 请求失败: {e}")
                raise SupabaseAuthError(f"HTTP 请求失败: {e}") from e

    async def update_user_metadata(
        self,
        user_id: str,
        metadata: dict,
    ) -> dict:
        """更新用户元数据（使用 Admin API）

        Args:
            user_id: Supabase 用户 ID (UUID)
            metadata: 要更新的元数据

        Returns:
            更新后的用户信息

        Raises:
            SupabaseAuthError: 更新失败
        """
        headers = {
            "Authorization": f"Bearer {self.service_role_key}",
            "apikey": self.service_role_key,
        }

        async with httpx.AsyncClient() as client:
            try:
                response = await client.put(
                    f"{self.url}/auth/v1/admin/users/{user_id}",
                    headers=headers,
                    json={"user_metadata": metadata},
                )

                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(f"更新用户元数据失败: {response.status_code} - {response.text}")
                    raise SupabaseAuthError(f"更新失败: {response.status_code}")

            except httpx.HTTPError as e:
                logger.error(f"Supabase HTTP 请求失败: {e}")
                raise SupabaseAuthError(f"HTTP 请求失败: {e}") from e


# 全局客户端实例
_supabase_client: Optional[SupabaseClient] = None


def get_supabase_client() -> SupabaseClient:
    """获取 Supabase 客户端实例

    Returns:
        SupabaseClient 实例
    """
    global _supabase_client
    if _supabase_client is None:
        _supabase_client = SupabaseClient()
    return _supabase_client
