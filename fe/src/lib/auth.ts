/**
 * 统一的认证管理工具
 * 提供一致的 token 存储和认证状态检查
 */

const TOKEN_KEY = 'access_token';

/**
 * 获取存储的 token (从 sessionStorage)
 */
export function getToken(): string | null {
  return sessionStorage.getItem(TOKEN_KEY);
}

/**
 * 设置 token (存储到 sessionStorage)
 */
export function setToken(token: string): void {
  sessionStorage.setItem(TOKEN_KEY, token);
}

/**
 * 移除 token (从 sessionStorage)
 */
export function removeToken(): void {
  sessionStorage.removeItem(TOKEN_KEY);
}

/**
 * 检查用户是否已认证
 */
export function isAuthenticated(): boolean {
  return !!getToken();
}

/**
 * 清除所有认证数据
 */
export function clearAuth(): void {
  removeToken();
  // 同时清除 Zustand persist 存储的数据
  sessionStorage.removeItem('auth-storage');
}
