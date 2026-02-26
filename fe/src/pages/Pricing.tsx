import { useNavigate } from 'react-router-dom';
import { Check, Crown, Shield, Zap } from 'lucide-react';
import { SUBSCRIPTION_PLANS } from '@/constants';
import { useAuthStore } from '@/stores';

export function Pricing() {
  const navigate = useNavigate();
  const { user } = useAuthStore();

  const handleSubscribe = async (planType: 'basic' | 'pro') => {
    // TODO: 实现支付流程
    alert(`订阅${SUBSCRIPTION_PLANS[planType].name}功能开发中...`);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="text-center mb-12">
        <h1 className="text-3xl font-bold text-gray-900 mb-4">
          升级会员，解锁更多功能
        </h1>
        <p className="text-gray-600">
          选择最适合您的方案，享受专业级的AI换装服务
        </p>
      </div>

      {/* Pricing Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-8 mb-16">
        {/* Free Plan */}
        <div className="bg-white rounded-2xl p-8 border border-gray-200 hover:shadow-lg transition-shadow">
          <div className="text-center mb-8">
            <h3 className="text-xl font-bold text-gray-900 mb-2">
              {SUBSCRIPTION_PLANS.free.name}
            </h3>
            <div className="flex items-baseline justify-center gap-1">
              <span className="text-4xl font-bold">¥{SUBSCRIPTION_PLANS.free.price}</span>
              <span className="text-gray-500">/月</span>
            </div>
          </div>

          <ul className="space-y-4 mb-8">
            {SUBSCRIPTION_PLANS.free.features.map((feature, index) => (
              <li key={index} className="flex items-center gap-3">
                <div className="w-5 h-5 rounded-full bg-gray-100 flex items-center justify-center">
                  <Check className="w-3 h-3 text-gray-500" />
                </div>
                <span className="text-gray-700">{feature}</span>
              </li>
            ))}
          </ul>

          <button
            disabled={user?.plan_type === 'free'}
            className="w-full py-4 bg-gray-100 text-gray-700 font-semibold rounded-xl hover:bg-gray-200 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {user?.plan_type === 'free' ? '当前方案' : '免费使用'}
          </button>
        </div>

        {/* Basic Plan - Featured */}
        <div className="bg-white rounded-2xl p-8 border-2 border-taobao-orange shadow-xl relative transform md:-translate-y-4">
          <div className="absolute -top-4 left-1/2 -translate-x-1/2 px-4 py-1 bg-taobao-orange text-white text-sm font-bold rounded-full flex items-center gap-1">
            <Crown className="w-4 h-4" />
            推荐
          </div>

          <div className="text-center mb-8">
            <h3 className="text-xl font-bold text-gray-900 mb-2">
              {SUBSCRIPTION_PLANS.basic.name}
            </h3>
            <div className="flex items-baseline justify-center gap-1">
              <span className="text-4xl font-bold text-taobao-orange">
                ¥{SUBSCRIPTION_PLANS.basic.price}
              </span>
              <span className="text-gray-500">/月</span>
            </div>
          </div>

          <ul className="space-y-4 mb-8">
            {SUBSCRIPTION_PLANS.basic.features.map((feature, index) => (
              <li key={index} className="flex items-center gap-3">
                <div className="w-5 h-5 rounded-full bg-orange-100 flex items-center justify-center">
                  <Check className="w-3 h-3 text-taobao-orange" />
                </div>
                <span className="text-gray-700">{feature}</span>
              </li>
            ))}
          </ul>

          <button
            onClick={() => handleSubscribe('basic')}
            disabled={user?.plan_type === 'basic'}
            className="w-full py-4 bg-taobao-orange text-white font-bold rounded-xl shadow-lg shadow-orange-100 hover:bg-orange-600 transition-all disabled:bg-gray-300 disabled:text-gray-500 disabled:cursor-not-allowed"
          >
            {user?.plan_type === 'basic' ? '当前方案' : '立即订阅'}
          </button>
        </div>

        {/* Pro Plan */}
        <div className="bg-white rounded-2xl p-8 border border-gray-200 hover:shadow-lg transition-shadow">
          <div className="text-center mb-8">
            <h3 className="text-xl font-bold text-gray-900 mb-2">
              {SUBSCRIPTION_PLANS.pro.name}
            </h3>
            <div className="flex items-baseline justify-center gap-1">
              <span className="text-4xl font-bold">¥{SUBSCRIPTION_PLANS.pro.price}</span>
              <span className="text-gray-500">/月</span>
            </div>
          </div>

          <ul className="space-y-4 mb-8">
            {SUBSCRIPTION_PLANS.pro.features.map((feature, index) => (
              <li key={index} className="flex items-center gap-3">
                <div className="w-5 h-5 rounded-full bg-orange-100 flex items-center justify-center">
                  <Zap className="w-3 h-3 text-taobao-orange" />
                </div>
                <span className="text-gray-700">{feature}</span>
              </li>
            ))}
          </ul>

          <button
            onClick={() => handleSubscribe('pro')}
            disabled={user?.plan_type === 'pro'}
            className="w-full py-4 bg-gray-900 text-white font-bold rounded-xl hover:bg-gray-800 transition-colors disabled:bg-gray-300 disabled:text-gray-500 disabled:cursor-not-allowed"
          >
            {user?.plan_type === 'pro' ? '当前方案' : '联系我们'}
          </button>
        </div>
      </div>

      {/* FAQ Section */}
      <div className="max-w-2xl mx-auto">
        <h2 className="text-2xl font-bold text-center mb-8">常见问题</h2>

        <div className="space-y-4">
          {[
            {
              q: '如何查看我的剩余配额？',
              a: '您可以在页面右上角看到当前的配额使用情况，也可以在会员中心查看详细信息。',
            },
            {
              q: '可以随时取消订阅吗？',
              a: '是的，您可以随时取消订阅。取消后，您仍可使用当前订阅期内的所有功能，直到订阅期结束。',
            },
            {
              q: '支持哪些支付方式？',
              a: '我们支持支付宝、微信支付、银行卡等多种支付方式。',
            },
          ].map((item, index) => (
            <div
              key={index}
              className="bg-white rounded-xl p-6 border border-gray-100"
            >
              <h3 className="font-bold text-gray-900 mb-2">{item.q}</h3>
              <p className="text-gray-600">{item.a}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Trust Badges */}
      <div className="flex justify-center gap-8 mt-16 text-sm text-gray-500">
        <div className="flex items-center gap-2">
          <Shield className="w-5 h-5 text-green-500" />
          安全支付保障
        </div>
        <div className="flex items-center gap-2">
          <span className="text-lg">📞</span>
          7x24小时客服
        </div>
        <div className="flex items-center gap-2">
          <span className="text-lg">💎</span>
          30天退款保证
        </div>
      </div>
    </div>
  );
}
