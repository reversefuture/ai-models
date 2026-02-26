import { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Check, Clock, AlertCircle, Home, ArrowLeft, MessageCircle } from 'lucide-react';
import { usePaymentStore, useAuthStore } from '@/stores';
import type { PaymentPackage } from '@/types';

// 固定套餐显示配置
const PACKAGE_DISPLAY = [
  { amount: 500, quotaCount: 5, name: '体验套餐', description: '适合初次体验' },
  { amount: 1000, quotaCount: 12, name: '基础套餐', description: '超高性价比' },
  { amount: 2000, quotaCount: 25, name: '标准套餐', description: '热门推荐' },
  { amount: 5000, quotaCount: 72, name: '高级套餐', description: '大量换装需求' },
  { amount: 10000, quotaCount: 167, name: '专业套餐', description: '超大优惠' },
];

export function Payment() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const redirectPath = searchParams.get('redirect') || '/studio';

  const {
    currentOrder,
    packages,
    isPolling,
    countdown,
    priceCalculation,
    fetchPackages,
    createOrder,
    startPolling,
    stopPolling,
    setCurrentOrder,
    calculatePrice,
    setCountdown,
    clear,
  } = usePaymentStore();

  const { user } = useAuthStore();

  // 状态
  const [selectedPackage, setSelectedPackage] = useState<PaymentPackage | null>(null);
  const [customQuota, setCustomQuota] = useState('');
  const [isCustom, setIsCustom] = useState(false);
  const [isCreating, setIsCreating] = useState(false);
  const [error, setError] = useState('');
  const [paymentConfig, setPaymentConfig] = useState<{ qr_code_url: string; contact_info: string } | null>(null);

  // 初始化 - 获取支付配置
  useEffect(() => {
    const loadConfig = async () => {
      try {
        const { paymentApi } = await import('@/api');
        const config = await paymentApi.getConfig();
        setPaymentConfig(config);
      } catch (err) {
        console.error('获取支付配置失败:', err);
      }
    };
    loadConfig();
    fetchPackages();
    return () => {
      stopPolling();
      clear();
    };
  }, []);

  // 倒计时
  useEffect(() => {
    if (countdown > 0 && currentOrder?.status === 'pending') {
      const timer = setTimeout(() => setCountdown(countdown - 1), 1000);
      return () => clearTimeout(timer);
    } else if (countdown === 0 && currentOrder?.status === 'pending') {
      // 倒计时结束，刷新订单状态
      if (currentOrder) {
        getOrderDetails(currentOrder.order_no);
      }
    }
  }, [countdown, currentOrder]);

  // 获取订单详情
  const getOrderDetails = async (orderNo: string) => {
    try {
      const { paymentApi } = await import('@/api');
      const order = await paymentApi.getOrder(orderNo);
      setCurrentOrder(order);
    } catch (err) {
      console.error('获取订单详情失败:', err);
    }
  };

  // 选择套餐
  const handleSelectPackage = (pkg: PaymentPackage) => {
    setIsCustom(false);
    setSelectedPackage(pkg);
    setCustomQuota('');
    setError('');
  };

  // 自定义次数
  const handleCustomQuotaChange = async (value: string) => {
    setCustomQuota(value);
    setIsCustom(true);
    setSelectedPackage(null);
    setError('');

    const quota = parseInt(value);
    if (quota && quota > 0) {
      try {
        await calculatePrice(quota);
      } catch (err) {
        console.error('计算价格失败:', err);
      }
    }
  };

  // 创建订单
  const handleCreateOrder = async (amount: number, quotaCount: number) => {
    if (isCreating || currentOrder) return;

    setIsCreating(true);
    setError('');

    try {
      const order = await createOrder(amount, quotaCount);
      startPolling(order.order_no);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : '创建订单失败';
      setError(message);
    } finally {
      setIsCreating(false);
    }
  };

  // 格式化倒计时
  const formatCountdown = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  // 格式化金额
  const formatAmount = (amount: number) => {
    return `¥${(amount / 100).toFixed(2)}`;
  };

  // 支付成功处理
  useEffect(() => {
    if (currentOrder?.status === 'paid') {
      stopPolling();
      // 刷新用户信息以更新配额
      useAuthStore.getState().refreshUser();
      // 3秒后跳转
      setTimeout(() => {
        navigate(redirectPath);
      }, 3000);
    }
  }, [currentOrder?.status, navigate, redirectPath]);

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 py-8 px-4">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <button
            onClick={() => navigate(redirectPath)}
            className="flex items-center gap-2 text-gray-600 hover:text-gray-900 transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
            <span>返回</span>
          </button>
          <div className="text-sm text-gray-500">
            剩余配额: <span className="font-semibold text-taobao-orange">{user?.quota_remaining || 0}</span> 次
          </div>
        </div>

        {!currentOrder ? (
          <>
            {/* 套餐选择 */}
            <div className="bg-white rounded-2xl shadow-sm p-6 mb-6">
              <h2 className="text-xl font-bold text-gray-900 mb-4">选择套餐</h2>
              <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
                {PACKAGE_DISPLAY.map((pkg) => (
                  <button
                    key={pkg.quotaCount}
                    onClick={() => handleSelectPackage(pkg as PaymentPackage)}
                    className={`p-4 rounded-xl border-2 transition-all ${
                      selectedPackage?.quota_count === pkg.quotaCount && !isCustom
                        ? 'border-taobao-orange bg-orange-50'
                        : 'border-gray-200 hover:border-orange-300'
                    }`}
                  >
                    <div className="text-sm font-semibold text-gray-900 mb-1">{pkg.name}</div>
                    <div className="text-lg font-bold text-taobao-orange mb-1">{formatAmount(pkg.amount)}</div>
                    <div className="text-xs text-gray-500">{pkg.quotaCount}次</div>
                  </button>
                ))}
              </div>
            </div>

            {/* 自定义次数 */}
            <div className="bg-white rounded-2xl shadow-sm p-6 mb-6">
              <h2 className="text-xl font-bold text-gray-900 mb-4">自定义次数</h2>
              <div className="flex items-center gap-4">
                <input
                  type="number"
                  min="1"
                  value={customQuota}
                  onChange={(e) => handleCustomQuotaChange(e.target.value)}
                  placeholder="输入次数"
                  className="flex-1 px-4 py-3 border border-gray-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-taobao-orange focus:border-transparent"
                />
                <div className="text-right">
                  <div className="text-sm text-gray-500">折后价格</div>
                  {priceCalculation ? (
                    <div className="text-xl font-bold text-taobao-orange">
                      {formatAmount(priceCalculation.final_amount)}
                    </div>
                  ) : (
                    <div className="text-xl font-bold text-gray-400">--</div>
                  )}
                </div>
              </div>
              {priceCalculation && priceCalculation.discount < 100 && (
                <div className="mt-2 text-sm text-gray-500">
                  原价 {formatAmount(priceCalculation.amount)}，
                  享受 <span className="text-green-600 font-semibold">{priceCalculation.discount}%</span> 折扣
                </div>
              )}
            </div>

            {/* 创建订单按钮 */}
            <button
              onClick={() => {
                if (isCustom && priceCalculation) {
                  handleCreateOrder(priceCalculation.final_amount, parseInt(customQuota));
                } else if (selectedPackage) {
                  handleCreateOrder(selectedPackage.amount, selectedPackage.quota_count);
                }
              }}
              disabled={isCreating || (!selectedPackage && !priceCalculation)}
              className="w-full py-4 bg-taobao-orange text-white font-bold rounded-xl shadow-lg shadow-orange-100 hover:bg-orange-600 transition-all disabled:bg-gray-300 disabled:cursor-not-allowed"
            >
              {isCreating ? '创建中...' : '立即支付'}
            </button>

            {error && (
              <div className="mt-4 p-4 bg-red-50 text-red-600 rounded-xl flex items-center gap-2">
                <AlertCircle className="w-5 h-5 flex-shrink-0" />
                <span>{error}</span>
              </div>
            )}
          </>
        ) : (
          /* 支付中 */
          <div className="bg-white rounded-2xl shadow-sm p-8">
            {currentOrder.status === 'paid' ? (
              /* 支付成功 */
              <div className="text-center py-12">
                <div className="w-20 h-20 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-6">
                  <Check className="w-10 h-10 text-green-600" />
                </div>
                <h2 className="text-2xl font-bold text-gray-900 mb-2">支付成功！</h2>
                <p className="text-gray-600 mb-6">
                  已成功充值 {currentOrder.quota_count} 次配额
                </p>
                <p className="text-sm text-gray-500">
                  {countdown > 0 ? `${countdown} 秒后自动跳转` : '正在跳转...'}
                </p>
              </div>
            ) : currentOrder.status === 'expired' ? (
              /* 订单过期 */
              <div className="text-center py-12">
                <div className="w-20 h-20 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-6">
                  <Clock className="w-10 h-10 text-gray-400" />
                </div>
                <h2 className="text-2xl font-bold text-gray-900 mb-2">订单已过期</h2>
                <p className="text-gray-600 mb-6">
                  请重新创建订单
                </p>
                <button
                  onClick={() => setCurrentOrder(null)}
                  className="px-8 py-3 bg-taobao-orange text-white font-semibold rounded-xl hover:bg-orange-600 transition-colors"
                >
                  重新下单
                </button>
              </div>
            ) : (
              /* 等待支付 */
              <div className="text-center">
                <h2 className="text-2xl font-bold text-gray-900 mb-2">
                  扫码支付
                </h2>
                <p className="text-gray-600 mb-6">
                  请使用微信扫描下方二维码完成支付
                </p>

                {/* 倒计时 */}
                <div className="inline-flex items-center gap-2 px-4 py-2 bg-orange-50 rounded-full mb-6">
                  <Clock className="w-5 h-5 text-taobao-orange" />
                  <span className="font-semibold text-taobao-orange">
                    剩余时间: {formatCountdown(countdown)}
                  </span>
                </div>

                {/* 二维码 */}
                <div className="inline-block p-4 bg-white rounded-2xl shadow-md border-2 border-dashed border-gray-300 mb-6">
                  <img
                    src={paymentConfig?.qr_code_url || currentOrder.qr_code_url}
                    alt="微信支付二维码"
                    className="w-64 h-64"
                  />
                </div>

                {/* 订单信息 */}
                <div className="bg-gray-50 rounded-xl p-4 text-left max-w-sm mx-auto mb-6">
                  <div className="flex justify-between mb-2">
                    <span className="text-gray-600">订单号</span>
                    <span className="font-mono text-sm">{currentOrder.order_no}</span>
                  </div>
                  <div className="flex justify-between mb-2">
                    <span className="text-gray-600">支付金额</span>
                    <span className="font-bold text-taobao-orange">
                      {formatAmount(currentOrder.amount)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-600">获得次数</span>
                    <span className="font-semibold">{currentOrder.quota_count} 次</span>
                  </div>
                </div>

                {/* 联系方式 */}
                {paymentConfig?.contact_info && (
                  <div className="bg-blue-50 rounded-xl p-4 max-w-sm mx-auto mb-6">
                    <div className="flex items-center justify-center gap-2 text-blue-700">
                      <MessageCircle className="w-5 h-5" />
                      <span className="font-semibold">支付完成后请联系</span>
                    </div>
                    <p className="text-blue-900 font-bold mt-2">{paymentConfig.contact_info}</p>
                    <p className="text-blue-600 text-sm mt-1">请提供订单号以便确认支付</p>
                  </div>
                )}

                {/* 支付说明 */}
                <div className="text-sm text-gray-500 space-y-1">
                  <p>1. 请在15分钟内完成支付</p>
                  <p>2. 支付完成后请联系客服并提供订单号</p>
                  <p>3. 系统将每5秒自动检查支付状态</p>
                  <p>4. 确认后配额将自动到账</p>
                </div>
              </div>
            )}
          </div>
        )}

        {/* 返回首页按钮（支付完成后显示） */}
        {currentOrder?.status === 'paid' && countdown <= 0 && (
          <div className="mt-6 text-center">
            <button
              onClick={() => navigate('/')}
              className="inline-flex items-center gap-2 px-6 py-3 bg-gray-900 text-white font-semibold rounded-xl hover:bg-gray-800 transition-colors"
            >
              <Home className="w-5 h-5" />
              返回首页
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
