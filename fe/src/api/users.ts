import type { User } from '@/types';
import { api } from './client';

export const usersApi = {
  /**
   * 获取当前用户信息
   */
  getMe: async () => {
    const response = await api.get<User>('/api/v1/users/me');
    return response.data;
  },

  /**
   * 更新当前用户信息
   */
  updateMe: async (data: Partial<Pick<User, 'name' | 'avatar_url'>>) => {
    const response = await api.patch<User>('/api/v1/users/me', data);
    return response.data;
  },
};
