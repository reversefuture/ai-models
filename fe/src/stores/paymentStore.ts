import { create } from 'zustand';
import type { PaymentOrder, PaymentPackage, QuotaPriceCalculation } from '@/types';
import { paymentApi } from '@/api';

interface PaymentState {
  /* 状态 */
  currentOrder: PaymentOrder | null;
  packages: PaymentPackage[];
  isPolling: boolean;
  pollInterval: number | null;
  countdown: number;
  priceCalculation: QuotaPriceCalculation | null;

  /* 操作 */
  fetchPackages: () => Promise<void>;
  createOrder: (amount: number, quotaCount: number) => Promise<PaymentOrder>;
  startPolling: (orderNo: string) => void;
  stopPolling: () => void;
  setCurrentOrder: (order: PaymentOrder | null) => void;
  calculatePrice: (quotaCount: number) => Promise<QuotaPriceCalculation>;
  setCountdown: (seconds: number) => void;
  clear: () => void;
}

export const usePaymentStore = create<PaymentState>()((set, get) => ({
  /* 初始状态 */
  currentOrder: null,
  packages: [],
  isPolling: false,
  pollInterval: null,
  countdown: 0,
  priceCalculation: null,

  /* 获取套餐列表 */
  fetchPackages: async () => {
    const packages = await paymentApi.getPackages();
    set({ packages });
  },

  /* 创建支付订单 */
  createOrder: async (amount: number, quotaCount: number) => {
    const order = await paymentApi.createOrder(amount, quotaCount);
    set({ currentOrder: order, countdown: order.remaining_seconds });
    return order;
  },

  /* 开始轮询订单状态 */
  startPolling: (orderNo: string) => {
    if (get().isPolling) return;

    set({ isPolling: true });

    const interval = setInterval(async () => {
      try {
        const result = await paymentApi.getOrderStatus(orderNo);

        // 更新倒计时
        const { countdown } = get();
        if (countdown > 0) {
          set({ countdown: countdown - 1 });
        }

        // 如果订单已支付，停止轮询
        if (result.status === 'paid') {
          get().stopPolling();
          // 获取完整订单信息
          const order = await paymentApi.getOrder(orderNo);
          set({ currentOrder: order });
        }
        // 如果订单已过期或取消，也停止轮询
        else if (result.status === 'expired' || result.status === 'cancelled') {
          get().stopPolling();
          const order = await paymentApi.getOrder(orderNo);
          set({ currentOrder: order });
        }
      } catch (error) {
        console.error('轮询订单状态失败:', error);
      }
    }, 5000); // 每5秒轮询一次

    set({ pollInterval: interval as unknown as number });
  },

  /* 停止轮询 */
  stopPolling: () => {
    const { pollInterval } = get();
    if (pollInterval) {
      clearInterval(pollInterval);
      set({ pollInterval: null, isPolling: false });
    }
  },

  /* 设置当前订单 */
  setCurrentOrder: (order: PaymentOrder | null) => {
    set({ currentOrder: order });
    if (order) {
      set({ countdown: order.remaining_seconds });
    }
  },

  /* 计算价格 */
  calculatePrice: async (quotaCount: number) => {
    const calculation = await paymentApi.calculatePrice(quotaCount);
    set({ priceCalculation: calculation });
    return calculation;
  },

  /* 设置倒计时 */
  setCountdown: (seconds: number) => {
    set({ countdown: seconds });
  },

  /* 清除状态 */
  clear: () => {
    get().stopPolling();
    set({
      currentOrder: null,
      isPolling: false,
      countdown: 0,
      priceCalculation: null,
    });
  },
}));
