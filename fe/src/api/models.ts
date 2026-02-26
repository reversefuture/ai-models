import type { Model, ModelCreateRequest, ModelUpdateRequest } from '@/types';
import { api } from './client';

export const modelsApi = {
  /**
   * 获取用户的模特列表
   */
  list: async (params?: { skip?: number; limit?: number }) => {
    const response = await api.get<Model[]>('/api/v1/models', { params });
    return response.data;
  },

  /**
   * 创建新模特
   */
  create: async (data: ModelCreateRequest) => {
    const response = await api.post<Model>('/api/v1/models', data);
    return response.data;
  },

  /**
   * 获取指定模特信息
   */
  get: async (modelId: number) => {
    const response = await api.get<Model>(`/api/v1/models/${modelId}`);
    return response.data;
  },

  /**
   * 更新模特信息
   */
  update: async (modelId: number, data: ModelUpdateRequest) => {
    const response = await api.patch<Model>(`/api/v1/models/${modelId}`, data);
    return response.data;
  },

  /**
   * 删除模特
   */
  delete: async (modelId: number) => {
    await api.delete(`/api/v1/models/${modelId}`);
  },
};
