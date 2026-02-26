/**
 * Supabase 客户端配置
 *
 * 从环境变量中读取 Supabase 配置，创建 Supabase 客户端实例
 */

import { createClient } from '@supabase/supabase-js';

// 从环境变量获取 Supabase 配置
const supabaseUrl = import.meta.env.VITE_SUPABASE_URL || '';
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY || '';

if (!supabaseUrl) {
  throw new Error('VITE_SUPABASE_URL 环境变量未设置');
}

if (!supabaseAnonKey) {
  throw new Error('VITE_SUPABASE_ANON_KEY 环境变量未设置');
}

// 创建 Supabase 客户端
export const supabase = createClient(supabaseUrl, supabaseAnonKey, {
  auth: {
    // 自动刷新 token
    autoRefreshToken: true,
    // 检测会话变化
    detectSessionInUrl: true,
    // 持久化会话到 localStorage
    persistSession: true,
    // 在标签页之间同步会话
    storage: window.localStorage,
  },
});

/**
 * 获取当前访问令牌
 * 用于调用后端 API 时携带
 */
export async function getAccessToken(): Promise<string | null> {
  const {
    data: { session },
  } = await supabase.auth.getSession();
  return session?.access_token ?? null;
}

/**
 * 获取当前用户信息
 */
export async function getCurrentUser() {
  const {
    data: { user },
    error,
  } = await supabase.auth.getUser();

  if (error) {
    throw error;
  }

  return user;
}

/**
 * 登录
 */
export async function signIn(email: string, password: string) {
  const { data, error } = await supabase.auth.signInWithPassword({
    email,
    password,
  });

  if (error) {
    throw error;
  }

  return data;
}

/**
 * 注册
 */
export async function signUp(email: string, password: string, metadata?: { name?: string }) {
  // 获取当前环境的 URL
  const redirectUrl = import.meta.env.VITE_APP_URL || window.location.origin;

  const { data, error } = await supabase.auth.signUp({
    email,
    password,
    options: {
      data: metadata,
      // 邮箱确认后跳转到确认页面
      emailRedirectTo: `${redirectUrl}/auth/confirm`,
    },
  });

  if (error) {
    throw error;
  }

  return data;
}

/**
 * 登出
 */
export async function signOut() {
  const { error } = await supabase.auth.signOut();

  if (error) {
    throw error;
  }
}

/**
 * 监听认证状态变化
 */
export function onAuthStateChange(
  callback: (event: string, session: ReturnType<typeof supabase.auth.getSession>['data']['session']) => void
) {
  const {
    data: { subscription },
  } = supabase.auth.onAuthStateChange((_event, session) => {
    callback(_event, session);
  });

  return subscription;
}
