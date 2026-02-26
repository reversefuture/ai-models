import { api } from './client';
import type {
  PaymentOrder,
  PaymentPackage,
  QuotaPriceCalculation,
} from '@/types';

export const paymentApi = {
  /**
   * 获取支付配置（收款码和联系方式）
   */
  getConfig: () =>
    api.get<{ qr_code_url: string; contact_info: string }>('/api/v1/payment/config'),

  /**
   * 获取固定套餐列表
   */
  getPackages: () =>
    api.get<PaymentPackage[]>('/api/v1/payment/packages'),

  /**
   * 创建支付订单
   */
  createOrder: (amount: number, quotaCount: number) =>
    api.post<PaymentOrder>('/api/v1/payment/orders', {
      amount,
      quota_count: quotaCount,
    }),

  /**
   * 获取支付订单详情
   */
  getOrder: (orderNo: string) =>
    api.get<PaymentOrder>(`/api/v1/payment/orders/${orderNo}`),

  /**
   * 查询支付订单状态
   */
  getOrderStatus: (orderNo: string) =>
    api.get<{ status: string; order_no: string }>(
      `/api/v1/payment/orders/${orderNo}/status`
    ),

  /**
   * 计算次数对应的价格
   */
  calculatePrice: (quotaCount: number) =>
    api.get<QuotaPriceCalculation>('/api/v1/payment/quota-price', {
      params: { quota_count: quotaCount },
    }),

  /**
   * 获取当前用户的支付订单列表
   */
  getMyOrders: (limit = 20) =>
    api.get<PaymentOrder[]>('/api/v1/payment/my-orders', {
      params: { limit },
    }),
};
