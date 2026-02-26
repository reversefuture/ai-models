import { createBrowserRouter, redirect } from 'react-router-dom';
import { Layout } from '@/components/layout';
import { Login } from '@/pages/Login';
import { AuthConfirm } from '@/pages/AuthConfirm';
import { Dashboard } from '@/pages/Dashboard';
import { Studio } from '@/pages/Studio';
import { Progress } from '@/pages/Progress';
import { Results } from '@/pages/Results';
import { Models } from '@/pages/Models';
import { Pricing } from '@/pages/Pricing';
import { Payment } from '@/pages/Payment';
import type { RouteObject } from 'react-router-dom';
import { isAuthenticated } from '@/lib/auth';

/* 认证守卫 - 检查用户是否已登录 */
function authLoader() {
  if (!isAuthenticated()) {
    return redirect('/login');
  }
  return null;
}

/* 公共路由 - 已登录用户跳转到首页 */
function publicLoader() {
  if (isAuthenticated()) {
    return redirect('/');
  }
  return null;
}

/* 路由配置 */
const routes: RouteObject[] = [
  {
    path: '/login',
    element: <Login />,
    loader: publicLoader,
  },
  {
    path: '/auth/confirm',
    element: <AuthConfirm />,
    // 邮箱确认页面不需要认证检查
  },
  {
    path: '/',
    element: <Layout />,
    loader: authLoader,
    children: [
      {
        index: true,
        element: <Dashboard />,
      },
      {
        path: 'studio',
        element: <Studio />,
      },
      {
        path: 'progress/:taskId',
        element: <Progress />,
      },
      {
        path: 'results/:taskId',
        element: <Results />,
      },
      {
        path: 'models',
        element: <Models />,
      },
      {
        path: 'pricing',
        element: <Pricing />,
      },
      {
        path: 'payment',
        element: <Payment />,
      },
    ],
  },
  {
    path: '*',
    // 404页面，暂时重定向到首页
    loader: () => redirect('/'),
  },
];

/* 创建浏览器路由 */
export const router = createBrowserRouter(routes, {
  basename: '/',
});
