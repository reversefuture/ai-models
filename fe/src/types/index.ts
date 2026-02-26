/* ========== 用户相关类型 ========== */

import { AuthUser } from "@supabase/supabase-js";

export interface IUser {
  id: string;
  email: string;
  name?: string;
  avatar_url?: string;
  plan_type: PlanType;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
  quota_used?: number;
  quota_limit?: number;
  quota_remaining?: number;
}

export type SupabaseUser  = AuthUser

export type PlanType = 'free' | 'basic' | 'pro';

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  name?: string;
}

export interface AuthResponse {
  access_token: string;
  user: IUser;
}

/* ========== 模特相关类型 ========== */

export interface Model {
  id: number;
  user_id: string;  // 改为 string 以支持 UUID
  name: string;
  description?: string;
  image_url: string;
  category?: string;
  tags?: string[];
  is_default: boolean;
  quality_score?: number;
  resolution?: string;
  created_at: string;
  updated_at: string;
}

export interface ModelCreateRequest {
  name: string;
  description?: string;
  image_url: string;
  category?: string;
  tags?: string[];
}

export interface ModelUpdateRequest {
  name?: string;
  description?: string;
  category?: string;
  tags?: string[];
  is_default?: boolean;
}

/* ========== 任务相关类型 ========== */

export type TaskStatus = 'pending' | 'processing' | 'completed' | 'failed' | 'cancelled';

export type ModelProvider = 'mock' | 'zhipuai' | 'ark' | 'web_scraper';

export interface Task {
  id: number;
  user_id: string;  // 改为 string 以支持 UUID
  model_id: number;
  provider: ModelProvider;
  clothing_image_url: string;
  poses: string[];
  settings: Record<string, unknown>;
  status: TaskStatus;
  progress: number;
  error_message?: string;
  created_at: string;
  started_at?: number;
  completed_at?: number;
}

export interface TaskCreateRequest {
  model_id: number;
  provider: ModelProvider;
  clothing_image_url: string;
  poses: string[];
  settings?: Record<string, unknown>;
}

export interface TaskResult {
  id: number;
  task_id: number;
  pose: string;
  image_url: string;
  thumbnail_url?: string;
  created_at: string;
}

export interface TaskWithResults extends Task {
  results: TaskResult[];
}

/* ========== 订阅相关类型 ========== */

export type SubscriptionStatus = 'active' | 'cancelled' | 'expired' | 'pending';

export interface Subscription {
  id: number;
  user_id: string;  // 改为 string 以支持 UUID
  plan_type: PlanType;
  status: SubscriptionStatus;
  expires_at?: number;
  payment_method?: string;
  transaction_id?: string;
  auto_renew: boolean;
  created_at: string;
}

export interface Quota {
  id: number;
  user_id: string;  // 改为 string 以支持 UUID
  plan_type: string;
  used_count: number;
  limit: number;
  remaining: number;
  is_unlimited: boolean;
  reset_at: number;
}

/* ========== 姿势相关类型 ========== */

export interface Pose {
  id: string;
  label: string;
  icon: string;
}

/* ========== API响应类型 ========== */

export interface ApiResponse<T> {
  data: T;
  message?: string;
}

export interface ApiError {
  detail: string;
  status_code?: number;
}

/* ========== 分页类型 ========== */

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  has_next: boolean;
  has_prev: boolean;
}

/* ========== 支付相关类型 ========== */

export type PaymentOrderStatus = 'pending' | 'paid' | 'expired' | 'cancelled';

export interface PaymentOrder {
  id: number;
  order_no: string;
  amount: number;
  quota_count: number;
  status: PaymentOrderStatus;
  qr_code_url: string;
  expires_at: number;
  remaining_seconds: number;
  created_at: number;
  transaction_id?: string;
  paid_at?: number;
}

export interface PaymentPackage {
  amount: number;
  quota_count: number;
  name: string;
}

export interface QuotaPriceCalculation {
  amount: number;
  quota_count: number;
  discount: number;
  final_amount: number;
}
