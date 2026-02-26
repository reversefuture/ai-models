import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { supabase } from '@/lib/supabase';
import { useAuthStore } from '@/stores';

export function AuthConfirm() {
  const navigate = useNavigate();
  const { initialize } = useAuthStore();
  const [status, setStatus] = useState<'loading' | 'success' | 'error'>('loading');
  const [errorMessage, setErrorMessage] = useState('');

  useEffect(() => {
    const handleEmailConfirmation = async () => {
      try {
        // Supabase 会自动处理 URL 中的 token 并设置 session
        const {
          data: { session },
          error,
        } = await supabase.auth.getSession();

        if (error) {
          console.error('邮箱确认失败:', error);
          setStatus('error');
          setErrorMessage(error.message || '邮箱确认失败，请重试');
          return;
        }

        if (!session) {
          setStatus('error');
          setErrorMessage('未找到有效的会话，请重新登录');
          return;
        }

        // 重新初始化认证状态
        await initialize();

        setStatus('success');

        // 2秒后跳转到首页
        setTimeout(() => {
          navigate('/');
        }, 2000);
      } catch (err) {
        console.error('确认过程出错:', err);
        setStatus('error');
        setErrorMessage(err instanceof Error ? err.message : '确认过程出错');
      }
    };

    handleEmailConfirmation();
  }, [initialize, navigate]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-orange-50 to-white p-8">
      <div className="w-full max-w-md bg-white p-8 rounded-2xl shadow-lg border border-gray-100 text-center">
        {status === 'loading' && (
          <>
            <div className="inline-block animate-spin rounded-full h-16 w-16 border-b-4 border-taobao-orange mb-6"></div>
            <h2 className="text-2xl font-bold text-gray-900 mb-4">正在确认您的邮箱...</h2>
            <p className="text-gray-600">请稍候，我们正在验证您的账号。</p>
          </>
        )}

        {status === 'success' && (
          <>
            <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-6">
              <svg
                className="w-8 h-8 text-green-600"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M5 13l4 4L19 7"
                />
              </svg>
            </div>
            <h2 className="text-2xl font-bold text-gray-900 mb-4">邮箱确认成功！</h2>
            <p className="text-gray-600 mb-6">您的账号已激活，正在跳转到首页...</p>
            <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-taobao-orange"></div>
          </>
        )}

        {status === 'error' && (
          <>
            <div className="w-16 h-16 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-6">
              <svg
                className="w-8 h-8 text-red-600"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M6 18L18 6M6 6l12 12"
                />
              </svg>
            </div>
            <h2 className="text-2xl font-bold text-gray-900 mb-4">确认失败</h2>
            <p className="text-gray-600 mb-6">{errorMessage}</p>
            <button onClick={() => navigate('/login')} className="btn-primary w-full">
              返回登录
            </button>
          </>
        )}
      </div>
    </div>
  );
}
