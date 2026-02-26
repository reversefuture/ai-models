/* 应用常量 */

import type { Pose } from '@/types';

/* 预设姿势列表 */
export const POSES: Pose[] = [
  { id: 'front', label: '正面直立', icon: '🧍' },
  { id: 'side', label: '侧面45度', icon: '🚶' },
  { id: 'back', label: '背面展示', icon: '👤' },
  { id: 'sit', label: '优雅坐姿', icon: '🪑' },
  { id: 'walk', label: '行走动态', icon: '🏃' },
  { id: 'pocket', label: '插口袋', icon: '👖' },
  { id: 'hand-on-hip', label: '单手叉腰', icon: '💃' },
  { id: 'details', label: '特写姿势', icon: '🔍' },
];

/* 应用配置 */
export const APP_CONFIG = {
  MAX_UPLOAD_SIZE: 10 * 1024 * 1024, // 10MB
  ALLOWED_IMAGE_TYPES: ['image/jpeg', 'image/png', 'image/webp'],
  POLLING_INTERVAL: 2000, // 任务轮询间隔（毫秒）
} as const;

/* 模特分类 */
export const MODEL_CATEGORIES = [
  { id: 'all', label: '全部' },
  { id: 'summer', label: '夏季' },
  { id: 'winter', label: '冬季' },
  { id: 'sport', label: '运动' },
  { id: 'japanese', label: '日系' },
  { id: 'western', label: '欧美' },
  { id: 'active', label: '在用' },
] as const;

/* 订阅计划配置 */
export const SUBSCRIPTION_PLANS = {
  free: {
    name: '免费版',
    price: 0,
    quota: 10,
    features: ['10次换装/月', '基础功能', '基础导出'],
  },
  basic: {
    name: '基础版',
    price: 99,
    quota: 100,
    features: [
      '100次换装/月',
      '多姿势展示',
      '历史记录30天',
      '高清导出',
      '优先客服',
      '无水印',
    ],
  },
  pro: {
    name: '专业版',
    price: 299,
    quota: -1, // 无限
    features: [
      '无限换装',
      '批量处理',
      '历史记录永久保存',
      '优先队列',
      'API访问',
      '私有部署',
    ],
  },
} as const;
