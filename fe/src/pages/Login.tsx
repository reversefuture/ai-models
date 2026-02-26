import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '@/stores';
import { isValidEmail } from '@/lib/utils';

export function Login() {
  const navigate = useNavigate();
  const { login, register, initialize, isAuthenticated, isLoading: isAuthLoading } = useAuthStore();

  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [hasInitialized, setHasInitialized] = useState(false);
  const [showEmailConfirmation, setShowEmailConfirmation] = useState(false);

  // 初始化：检查 sessionStorage 中是否有 token
  useEffect(() => {
    const init = async () => {
      await initialize();
      setHasInitialized(true);
    };
    init();
  }, [initialize]);

  // 如果已初始化且已认证，跳转到首页
  useEffect(() => {
    if (hasInitialized && isAuthenticated) {
      navigate('/');
    }
  }, [hasInitialized, isAuthenticated, navigate]);

  // 初始化中显示加载状态
  if (!hasInitialized || isAuthLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-taobao-orange"></div>
          <p className="mt-4 text-gray-600">加载中...</p>
        </div>
      </div>
    );
  }

  // 如果显示邮箱确认提示
  if (showEmailConfirmation) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-orange-50 to-white p-8">
        <div className="w-full max-w-md bg-white p-8 rounded-2xl shadow-lg border border-gray-100 text-center">
          <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-6">
            <svg className="w-8 h-8 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
            </svg>
          </div>
          <h2 className="text-2xl font-bold text-gray-900 mb-4">
            验证邮件已发送
          </h2>
          <p className="text-gray-600 mb-2">
            我们已向 <span className="font-semibold text-taobao-orange">{email}</span> 发送了一封验证邮件。
          </p>
          <p className="text-gray-600 mb-6">
            请查收邮件并点击其中的确认链接来激活您的账号。
          </p>
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6 text-sm text-left">
            <p className="font-semibold text-blue-900 mb-2">📧 提示：</p>
            <ul className="text-blue-700 space-y-1 ml-4 list-disc">
              <li>邮件可能需要几分钟才能送达</li>
              <li>如果未收到，请检查垃圾邮件文件夹</li>
              <li>确认后即可登录使用</li>
            </ul>
          </div>
          <button
            onClick={() => {
              setShowEmailConfirmation(false);
              setIsLogin(true);
              setEmail('');
              setPassword('');
              setName('');
            }}
            className="btn-primary w-full"
          >
            返回登录
          </button>
        </div>
      </div>
    );
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    // 验证输入
    if (!isValidEmail(email)) {
      setError('请输入有效的邮箱地址');
      return;
    }

    if (password.length < 8) {
      setError('密码长度至少为8位');
      return;
    }

    if (!isLogin && !name.trim()) {
      setError('请输入您的姓名');
      return;
    }

    setIsLoading(true);

    try {
      if (isLogin) {
        await login(email, password);
        navigate('/');
      } else {
        await register(email, password, name.trim());
        // 注册成功，显示邮箱确认提示
        setShowEmailConfirmation(true);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : isLogin
            ? '登录失败，请检查邮箱和密码'
            : '注册失败，邮箱可能已被注册'
      );
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex">
      {/* 左侧 - 品牌展示 */}
      <div className="hidden lg:flex lg:w-1/2 bg-gradient-to-br from-orange-50 to-white flex-col justify-center items-center p-12">
        <div className="max-w-md">
          <div className="flex items-center gap-3 mb-8">
            <div className="w-16 h-16 bg-taobao-orange rounded-2xl flex items-center justify-center">
              <span className="text-white font-bold text-3xl">V</span>
            </div>
            <h1 className="text-4xl font-bold">
              Virtual<span className="text-taobao-orange">Studio</span>
            </h1>
          </div>
          <h2 className="text-2xl font-semibold text-gray-800 mb-4">
            淘宝智能换装助手
          </h2>
          <p className="text-gray-600 text-lg leading-relaxed mb-8">
            30秒生成专业模特展示图，降低拍摄成本，提高商品上架效率。
          </p>
          <div className="flex items-center gap-6 text-sm text-gray-500">
            <div className="flex items-center gap-2">
              <span className="w-8 h-8 rounded-full bg-green-100 flex items-center justify-center text-green-600">
                ✓
              </span>
              <span>降本增效</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="w-8 h-8 rounded-full bg-green-100 flex items-center justify-center text-green-600">
                ✓
              </span>
              <span>多姿势展示</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="w-8 h-8 rounded-full bg-green-100 flex items-center justify-center text-green-600">
                ✓
              </span>
              <span>品牌统一</span>
            </div>
          </div>
        </div>
      </div>

      {/* 右侧 - 登录/注册表单 */}
      <div className="w-full lg:w-1/2 flex items-center justify-center p-8">
        <div className="w-full max-w-md">
          <div className="lg:hidden text-center mb-8">
            <div className="flex items-center justify-center gap-2 mb-4">
              <div className="w-10 h-10 bg-taobao-orange rounded-lg flex items-center justify-center">
                <span className="text-white font-bold text-xl">V</span>
              </div>
              <h1 className="text-2xl font-bold">
                Virtual<span className="text-taobao-orange">Studio</span>
              </h1>
            </div>
            <p className="text-gray-600">淘宝智能换装助手</p>
          </div>

          <div className="bg-white p-8 rounded-2xl shadow-lg border border-gray-100">
            <h2 className="text-2xl font-bold text-gray-900 mb-6">
              {isLogin ? '登录账号' : '创建新账号'}
            </h2>

            <form onSubmit={handleSubmit} className="space-y-4">
              {!isLogin && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    姓名
                  </label>
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="请输入您的姓名"
                    className="input"
                    disabled={isLoading}
                  />
                </div>
              )}

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  邮箱地址
                </label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="请输入邮箱地址"
                  className="input"
                  disabled={isLoading}
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  密码
                </label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="请输入密码（至少8位）"
                  className="input"
                  disabled={isLoading}
                  required
                  minLength={8}
                />
              </div>

              {error && (
                <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-600">
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={isLoading}
                className="btn-primary w-full"
              >
                {isLoading ? '处理中...' : isLogin ? '登录' : '注册'}
              </button>
            </form>

            <div className="mt-6 text-center">
              <button
                type="button"
                onClick={() => {
                  setIsLogin(!isLogin);
                  setError('');
                }}
                className="text-sm text-taobao-orange font-medium hover:underline"
              >
                {isLogin ? '还没有账号？立即注册' : '已有账号？立即登录'}
              </button>
            </div>

            <div className="mt-6 pt-6 border-t border-gray-100">
              <p className="text-xs text-gray-400 text-center mb-4">
                或使用以下方式登录
              </p>
              <div className="flex justify-center gap-4">
                <button
                  type="button"
                  className="px-6 py-2 border border-gray-200 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 transition-colors"
                >
                  微信
                </button>
                <button
                  type="button"
                  className="px-6 py-2 border border-gray-200 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 transition-colors"
                >
                  支付宝
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
