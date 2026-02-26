import { create } from 'zustand';
import type { Model, ModelCreateRequest, ModelUpdateRequest } from '@/types';
import { modelsApi } from '@/api';

interface ModelState {
  /* 状态 */
  models: Model[];
  selectedModel: Model | null;
  isLoading: boolean;
  error: string | null;

  /* 操作 */
  fetchModels: () => Promise<void>;
  createModel: (data: ModelCreateRequest) => Promise<Model>;
  updateModel: (modelId: number, data: ModelUpdateRequest) => Promise<void>;
  deleteModel: (modelId: number) => Promise<void>;
  setSelectedModel: (model: Model | null) => void;
}

export const useModelStore = create<ModelState>((set, get) => ({
  /* 初始状态 */
  models: [],
  selectedModel: null,
  isLoading: false,
  error: null,

  /* 获取模特列表 */
  fetchModels: async () => {
    set({ isLoading: true, error: null });
    try {
      const models = await modelsApi.list();
      set({ models, isLoading: false });

      // 如果没有选中的模特，选中默认模特或第一个
      const { selectedModel } = get();
      if (!selectedModel && models.length > 0) {
        const defaultModel = models.find((m) => m.is_default) || models[0];
        set({ selectedModel: defaultModel });
      }
    } catch (error) {
      set({
        error: error instanceof Error ? error.message : '获取模特列表失败',
        isLoading: false,
      });
    }
  },

  /* 创建新模特 */
  createModel: async (data: ModelCreateRequest) => {
    set({ isLoading: true, error: null });
    try {
      const newModel = await modelsApi.create(data);
      set((state) => ({
        models: [...state.models, newModel],
        isLoading: false,
      }));
      return newModel;
    } catch (error) {
      set({
        error: error instanceof Error ? error.message : '创建模特失败',
        isLoading: false,
      });
      throw error;
    }
  },

  /* 更新模特 */
  updateModel: async (modelId: number, data: ModelUpdateRequest) => {
    set({ isLoading: true, error: null });
    try {
      const updatedModel = await modelsApi.update(modelId, data);
      set((state) => ({
        models: state.models.map((m) => (m.id === modelId ? updatedModel : m)),
        selectedModel:
          state.selectedModel?.id === modelId ? updatedModel : state.selectedModel,
        isLoading: false,
      }));
    } catch (error) {
      set({
        error: error instanceof Error ? error.message : '更新模特失败',
        isLoading: false,
      });
      throw error;
    }
  },

  /* 删除模特 */
  deleteModel: async (modelId: number) => {
    set({ isLoading: true, error: null });
    try {
      await modelsApi.delete(modelId);
      set((state) => ({
        models: state.models.filter((m) => m.id !== modelId),
        selectedModel:
          state.selectedModel?.id === modelId ? null : state.selectedModel,
        isLoading: false,
      }));
    } catch (error) {
      set({
        error: error instanceof Error ? error.message : '删除模特失败',
        isLoading: false,
      });
      throw error;
    }
  },

  /* 设置选中的模特 */
  setSelectedModel: (model: Model | null) => {
    set({ selectedModel: model });
  },
}));
