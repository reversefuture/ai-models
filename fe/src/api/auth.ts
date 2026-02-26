import type { AuthResponse, LoginRequest, RegisterRequest, SupabaseUser, User } from '@/types';
import { api } from './client';

export const authApi = {
  /**
   * 用户注册
   */
  register: async (data: RegisterRequest) => {
    const response = await api.post<AuthResponse>('/api/v1/auth/register', data);
    return response.data;
  },

  /**
   * 用户登录
   */
  login: async (data: LoginRequest) => {
    const response = await api.post<AuthResponse>('/api/v1/auth/login', data);
    return response.data;
  },

  /**
   * 用户登出
   */
  logout: async () => {
    const response = await api.post<{ message: string }>('/api/v1/auth/logout');
    return response.data;
  },

  /**
   * 获取当前用户信息
   */
  getCurrentUser: async () => {
    const response = await api.get<User>('/api/v1/auth/current-user');
    return response.data;
  },

  /**
   * 同步 Supabase 用户到后端数据库
   * 前端注册成功后调用此接口
   */
  syncSupabaseUser: async (user:SupabaseUser) => {
    const response = await api.post<{ message: string; user: User }>('/api/v1/auth/sync-supabase-user', user);
    return response.data;
  },
};
