import { api } from './client';

export interface UploadImageResponse {
  url: string;
  filename: string;
}

export interface RecentImage {
  key: string;
  url: string;
  filename: string;
  size: number;
  last_modified: string;
}

export interface RecentImagesResponse {
  images: RecentImage[];
  count: number;
}

export const uploadsApi = {
  /**
   * 上传衣服图片
   */
  uploadImage: async (file: File) => {
    const response = await api.upload<UploadImageResponse>('/api/v1/uploads/images', file);
    return response.data;
  },

  /**
   * 获取最近上传的衣服图片
   */
  getRecentImages: async (limit: number = 5) => {
    const response = await api.get<RecentImagesResponse>('/api/v1/uploads/images/recent', {
      params: { limit },
    });
    return response.data;
  },
};
