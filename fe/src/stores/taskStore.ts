import { create } from 'zustand';
import type { Task, TaskCreateRequest, TaskWithResults } from '@/types';
import { tasksApi } from '@/api';

interface TaskState {
  /* 状态 */
  tasks: Task[];
  currentTask: TaskWithResults | null;
  isLoading: boolean;
  isGenerating: boolean;
  error: string | null;

  /* 操作 */
  fetchTasks: () => Promise<void>;
  createTask: (data: TaskCreateRequest) => Promise<Task>;
  getTask: (taskId: number) => Promise<TaskWithResults>;
  deleteTask: (taskId: number) => Promise<void>;
  setCurrentTask: (task: TaskWithResults | null) => void;
}

export const useTaskStore = create<TaskState>((set, get) => ({
  /* 初始状态 */
  tasks: [],
  currentTask: null,
  isLoading: false,
  isGenerating: false,
  error: null,

  /* 获取任务列表 */
  fetchTasks: async () => {
    set({ isLoading: true, error: null });
    try {
      const tasks = await tasksApi.list();
      set({ tasks, isLoading: false });
    } catch (error) {
      set({
        error: error instanceof Error ? error.message : '获取任务列表失败',
        isLoading: false,
      });
    }
  },

  /* 创建新任务 */
  createTask: async (data: TaskCreateRequest) => {
    set({ isGenerating: true, error: null });
    try {
      const task = await tasksApi.create(data);
      set((state) => ({
        tasks: [task, ...state.tasks],
        isGenerating: false,
      }));
      return task;
    } catch (error) {
      set({
        error: error instanceof Error ? error.message : '创建任务失败',
        isGenerating: false,
      });
      throw error;
    }
  },

  /* 获取任务详情 */
  getTask: async (taskId: number) => {
    set({ isLoading: true, error: null });
    try {
      const task = await tasksApi.get(taskId);
      set({ currentTask: task, isLoading: false });
      return task;
    } catch (error) {
      set({
        error: error instanceof Error ? error.message : '获取任务详情失败',
        isLoading: false,
      });
      throw error;
    }
  },

  /* 删除任务 */
  deleteTask: async (taskId: number) => {
    set({ isLoading: true, error: null });
    try {
      await tasksApi.delete(taskId);
      set((state) => ({
        tasks: state.tasks.filter((t) => t.id !== taskId),
        currentTask: state.currentTask?.id === taskId ? null : state.currentTask,
        isLoading: false,
      }));
    } catch (error) {
      set({
        error: error instanceof Error ? error.message : '删除任务失败',
        isLoading: false,
      });
      throw error;
    }
  },

  /* 设置当前任务 */
  setCurrentTask: (task: TaskWithResults | null) => {
    set({ currentTask: task });
  },
}));
