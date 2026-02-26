import type { Task, TaskCreateRequest, TaskWithResults } from '@/types';
import { api } from './client';

export const tasksApi = {
  /**
   * 获取用户的任务列表
   */
  list: async (params?: { skip?: number; limit?: number }) => {
    const response = await api.get<Task[]>('/api/v1/tasks', { params });
    return response.data;
  },

  /**
   * 创建新任务
   */
  create: async (data: TaskCreateRequest) => {
    const response = await api.post<Task>('/api/v1/tasks', data);
    return response.data;
  },

  /**
   * 获取指定任务信息（包含结果）
   */
  get: async (taskId: number) => {
    const response = await api.get<TaskWithResults>(`/api/v1/tasks/${taskId}`);
    return response.data;
  },

  /**
   * 删除任务
   */
  delete: async (taskId: number) => {
    await api.delete(`/api/v1/tasks/${taskId}`);
  },
};
