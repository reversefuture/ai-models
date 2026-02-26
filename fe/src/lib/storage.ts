/* 本地存储最近上传的图片 */

interface RecentImage {
  url: string;
  dataUrl: string;
  filename: string;
  timestamp: number;
}

const STORAGE_KEY = 'recent_clothing_images';
const MAX_RECENT_IMAGES = 5;

export const recentImagesStorage = {
  get(): RecentImage[] {
    try {
      const data = localStorage.getItem(STORAGE_KEY);
      if (!data) return [];
      return JSON.parse(data);
    } catch {
      return [];
    }
  },

  add(image: Omit<RecentImage, 'timestamp'>): void {
    const images = this.get();
    const newImage: RecentImage = {
      ...image,
      timestamp: Date.now(),
    };

    // 移除重复的图片
    const filtered = images.filter((img) => img.url !== image.url);

    // 添加新图片到开头
    filtered.unshift(newImage);

    // 只保留最近5张
    const trimmed = filtered.slice(0, MAX_RECENT_IMAGES);

    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(trimmed));
    } catch {
      // 存储空间不足时，移除最早的图片再试
      if (trimmed.length > 1) {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(trimmed.slice(0, MAX_RECENT_IMAGES - 1)));
      }
    }
  },

  clear(): void {
    localStorage.removeItem(STORAGE_KEY);
  },
};
