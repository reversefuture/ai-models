/**
 * 认证状态管理 - 使用 Supabase Auth
 */

import { create } from 'zustand';
import type { IUser,PlanType } from '@/types';
import type { Session } from '@supabase/supabase-js';
import { authApi } from '@/api';
import {
  supabase,
  signIn,
  signUp as supabaseSignUp,
  signOut as supabaseSignOut,
  getAccessToken,
  onAuthStateChange,
} from '@/lib/supabase';

interface AuthState {
  /* 状态 */
  user: IUser | null;
  session: Session | null;
  token: string | null;
  auth_token: string | null;  // 新增：Supabase access token
  isAuthenticated: boolean;
  isLoading: boolean;

  /* 操作 */
  initialize: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, name?: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  setToken: (token: string) => Promise<void>;
}

export const useAuthStore = create<AuthState>()((set, get) => ({
  /* 初始状态 */
  user: null,
  session: null,
  token: null,
  auth_token: null,
  isAuthenticated: false,
  isLoading: true,



  /* 初始化 - 从 sessionStorage 加载数据或从 Supabase 获取会话 */
  initialize: async () => {
    if(get().user && get().session){
      return;
    }
    set({ isLoading: true });

    try {
      // 1. 优先从 sessionStorage 恢复状态
      const cachedSession = sessionStorage.getItem('supabase_session');
      const cachedAuthToken = sessionStorage.getItem('supabase_auth_token');

      if (cachedSession && cachedAuthToken) {
        try {
          const session = JSON.parse(cachedSession) as Session;

          // 使用缓存的 token 获取用户信息
          const user = await authApi.getCurrentUser();

          set({
            user,
            session,
            token: session.access_token,
            auth_token: cachedAuthToken,
            isAuthenticated: true,
            isLoading: false,
          });
          return;
        } catch (cacheError) {
          console.warn('从缓存恢复失败，尝试从 Supabase 获取:', cacheError);
          // 清除无效缓存
          sessionStorage.removeItem('supabase_session');
          sessionStorage.removeItem('supabase_auth_token');
        }
      }

      // 2. 从 Supabase 获取当前会话
      const {
        data: { session },
      } = await supabase.auth.getSession();

      if (!session) {
        set({
          user: null,
          session: null,
          token: null,
          auth_token: null,
          isAuthenticated: false,
          isLoading: false,
        });
        return;
      }

      // 3. 存储到 sessionStorage
      sessionStorage.setItem('supabase_session', JSON.stringify(session));
      sessionStorage.setItem('supabase_auth_token', session.access_token);

      // 4. 使用 Supabase token 从后端获取完整用户信息
      const user = await authApi.getCurrentUser();

      set({
        user,
        session,
        token: session.access_token,
        auth_token: session.access_token,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (error) {
      console.error('初始化认证失败:', error);
      // 清除所有缓存
      sessionStorage.removeItem('supabase_session');
      sessionStorage.removeItem('supabase_auth_token');
      set({
        user: null,
        session: null,
        token: null,
        auth_token: null,
        isAuthenticated: false,
        isLoading: false,
      });
    }
  },

  /* 登录 - 使用 Supabase Auth */
  login: async (email: string, password: string) => {
    set({ isLoading: true });
    try {
      // 使用 Supabase 登录
      const res = await signIn(email, password);
      console.log(">> login res: ", res);
      const { session, user } = res;

      if (!session || !session.access_token) {
        throw new Error('登录失败：未获取到会话');
      }

      // 存储到 sessionStorage
      sessionStorage.setItem('supabase_session', JSON.stringify(session));
      sessionStorage.setItem('supabase_auth_token', session.access_token);

      // 使用 session.access_token 从后端获取完整用户信息
      // 后端会验证 Supabase JWT token 并返回用户数据
      const backendUser = await authApi.getCurrentUser();

      set({
        user: backendUser,
        session: session,
        token: session.access_token,
        auth_token: session.access_token,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (error) {
      set({ isLoading: false });
      throw error;
    }
  },

  /* 注册 - 使用 Supabase Auth */
  register: async (email: string, password: string, name?: string) => {
    set({ isLoading: true });
    try {
      // 步骤 1: 使用 Supabase 注册
      const res = await supabaseSignUp(email, password, { name });
      console.log('>> reg res:', res);

      const { user, session } = res;

      if (!user) {
        throw new Error('注册失败：未获取到用户');
      }

      // 检查是否需要邮箱确认
      if (!session) {
        // 需要邮箱确认，不自动登录
        set({ isLoading: false });
        // 不抛出错误，返回特殊标记让前端显示提示
        return;
      }

      // 如果邮箱已自动确认（开发环境或禁用了邮箱确认），则自动登录
      try {
        const syncResult = await authApi.syncSupabaseUser(user);
        console.log('用户数据同步成功:', syncResult);

        // 存储到 sessionStorage
        sessionStorage.setItem('supabase_session', JSON.stringify(session));
        sessionStorage.setItem('supabase_auth_token', session.access_token);

        // 获取完整用户信息
        const fullUser = await authApi.getCurrentUser();

        set({
          user: fullUser,
          session,
          token: session.access_token,
          auth_token: session.access_token,
          isAuthenticated: true,
          isLoading: false,
        });
      } catch (syncError) {
        console.error('同步用户数据失败:', syncError);
        set({ isLoading: false });
        throw new Error('注册成功但同步用户数据失败，请联系管理员');
      }
    } catch (error) {
      set({ isLoading: false });
      throw error;
    }
  },

  /* 登出 */
  logout: async () => {
    try {
      await supabaseSignOut();
    } catch (error) {
      console.error('Supabase 登出失败:', error);
    } finally {
      // 清除 sessionStorage
      sessionStorage.removeItem('supabase_session');
      sessionStorage.removeItem('supabase_auth_token');

      set({
        user: null,
        session: null,
        token: null,
        auth_token: null,
        isAuthenticated: false,
      });
    }
  },

  /* 刷新用户信息 - 从后端同步最新数据 */
  refreshUser: async () => {
    const { isAuthenticated } = get();

    if (!isAuthenticated) return;

    try {
      // 刷新 Supabase 会话
      const {
        data: { session },
      } = await supabase.auth.refreshSession();

      if (session) {
        // 更新 sessionStorage
        sessionStorage.setItem('supabase_session', JSON.stringify(session));
        sessionStorage.setItem('supabase_auth_token', session.access_token);
      }

      // 从后端获取最新用户信息
      const user = await authApi.getCurrentUser();

      set({
        user,
        session,
        token: session?.access_token ?? null,
        auth_token: session?.access_token ?? null,
      });
    } catch (error) {
      console.error('刷新用户信息失败:', error);
      // 如果刷新失败，执行登出
      await get().logout();
    }
  },

  /* 设置 token (用于第三方登录等场景) */
  setToken: async (token: string) => {
    try {
      // 使用 Supabase 的 setSession 方法设置会话
      const { data, error } = await supabase.auth.setSession({
        access_token: token,
        refresh_token: '', // 需要同时提供 refresh_token
      });

      if (error) {
        throw error;
      }

      if (data.session) {
        // 存储到 sessionStorage
        sessionStorage.setItem('supabase_session', JSON.stringify(data.session));
        sessionStorage.setItem('supabase_auth_token', data.session.access_token);

        const user = await authApi.getCurrentUser();

        set({
          user,
          session: data.session,
          token: data.session.access_token,
          auth_token: data.session.access_token,
          isAuthenticated: true,
        });
      }
    } catch (error) {
      console.error('设置 token 失败:', error);
      throw error;
    }
  },
}));

/* 初始化认证状态监听 */
let _authSubscription: ReturnType<typeof onAuthStateChange>['subscription'] | null = null;

/**
 * 启动 Supabase 认证状态监听
 * 应该在应用启动时调用一次
 */
export function initAuthStateListener() {
  if (_authSubscription) {
    return; // 已经初始化
  }

  _authSubscription = onAuthStateChange(async (event, session) => {
    console.log('Supabase 认证状态变化:', event, session ? '已登录' : '未登录');

    if (event === 'SIGNED_IN' && session) {
      // 用户登录 - 存储到 sessionStorage
      sessionStorage.setItem('supabase_session', JSON.stringify(session));
      sessionStorage.setItem('supabase_auth_token', session.access_token);

      try {
        const user = await authApi.getCurrentUser();
        useAuthStore.setState({
          user,
          session,
          token: session.access_token,
          auth_token: session.access_token,
          isAuthenticated: true,
          isLoading: false,
        });
      } catch (error) {
        console.error('获取用户信息失败:', error);
      }
    } else if (event === 'SIGNED_OUT') {
      // 用户登出 - 清除 sessionStorage
      sessionStorage.removeItem('supabase_session');
      sessionStorage.removeItem('supabase_auth_token');

      useAuthStore.setState({
        user: null,
        session: null,
        token: null,
        auth_token: null,
        isAuthenticated: false,
        isLoading: false,
      });
    } else if (event === 'TOKEN_REFRESHED' && session) {
      // Token 刷新 - 更新 sessionStorage
      sessionStorage.setItem('supabase_session', JSON.stringify(session));
      sessionStorage.setItem('supabase_auth_token', session.access_token);

      useAuthStore.setState({
        session,
        token: session.access_token,
        auth_token: session.access_token,
      });
    }
  });
}

/**
 * 获取当前访问令牌
 * 用于 API 请求中携带
 */
export async function getCurrentAccessToken(): Promise<string | null> {
  const { auth_token, token, session } = useAuthStore.getState();

  // 优先使用 store 中的 auth_token
  if (auth_token) {
    return auth_token;
  }

  // 其次使用 token
  if (token) {
    return token;
  }

  // 尝试从 sessionStorage 获取
  const cachedToken = sessionStorage.getItem('supabase_auth_token');
  if (cachedToken) {
    return cachedToken;
  }

  // 否则从 Supabase session 获取
  if (session) {
    return session.access_token;
  }

  // 最后尝试直接从 Supabase 获取
  return await getAccessToken();
}
