import { useState, useEffect, useCallback } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowRight, Check, Clock, AlertCircle } from 'lucide-react';
import { useModelStore, useTaskStore, useAuthStore } from '@/stores';
import { POSES } from '@/constants';
import { isValidImageFile, readFileAsDataURL } from '@/lib/utils';
import { uploadsApi, type RecentImage } from '@/api';
import type { ModelProvider } from '@/types';

const MODEL_PROVIDERS: { id: ModelProvider; name: string; description: string; icon: string }[] = [
  { id: 'mock', name: '模拟模式', description: '快速预览效果', icon: '⚡' },
  { id: 'zhipuai', name: '智谱AI', description: 'GLM图像生成', icon: '🎨' },
  { id: 'ark', name: '火山引擎', description: '豆包图像生成', icon: '🔥' },
  { id: 'web_scraper', name: '爬虫模式', description: 'Chrome自动化', icon: '🕷️' },
];

export function Studio() {
  const navigate = useNavigate();
  const { selectedModel, models, setSelectedModel } = useModelStore();
  const { createTask } = useTaskStore();
  const { user, refreshUser } = useAuthStore();

  const [clothesImage, setClothesImage] = useState<string | null>(null);
  const [clothesImageUrl, setClothesImageUrl] = useState<string | null>(null);
  const [selectedPoses, setSelectedPoses] = useState<string[]>(['front']);
  const [selectedProvider, setSelectedProvider] = useState<ModelProvider>('mock');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [recentImages, setRecentImages] = useState<RecentImage[]>([]);
  const [showQuotaAlert, setShowQuotaAlert] = useState(false);

  // 加载最近上传的图片
  const loadRecentImages = useCallback(async () => {
    try {
      const response = await uploadsApi.getRecentImages(5);
      setRecentImages(response.images);
    } catch (error) {
      console.error('加载最近图片失败:', error);
    }
  }, []);

  useEffect(() => {
    loadRecentImages();
    refreshUser();
  }, [loadRecentImages, refreshUser]);

  // 如果没有选中的模特，选中第一个
  useEffect(() => {
    if (!selectedModel && models.length > 0) {
      const defaultModel = models.find((m) => m.is_default) || models[0];
      setSelectedModel(defaultModel);
    }
  }, [selectedModel, models, setSelectedModel]);

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!isValidImageFile(file)) {
      alert('请上传有效的图片文件（JPG、PNG、WebP）');
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      alert('图片大小不能超过10MB');
      return;
    }

    setIsUploading(true);
    setClothesImage(null);
    setClothesImageUrl(null);

    try {
      // 读取图片用于预览
      const dataUrl = await readFileAsDataURL(file);
      setClothesImage(dataUrl);

      // 上传图片到后端
      const response = await uploadsApi.uploadImage(file);
      setClothesImageUrl(response.url);

      // 刷新最近图片列表
      loadRecentImages();
    } catch (error) {
      alert(error instanceof Error ? error.message : '上传图片失败，请重试');
      setClothesImage(null);
    } finally {
      setIsUploading(false);
    }
  };

  const togglePose = useCallback((id: string) => {
    setSelectedPoses((prev) =>
      prev.includes(id) ? prev.filter((p) => p !== id) : [...prev, id]
    );
  }, []);

  const selectRecentImage = useCallback((image: RecentImage) => {
    setClothesImage(image.url);
    setClothesImageUrl(image.url);
  }, []);

  const handleGenerate = async () => {
    if (!selectedModel || !clothesImageUrl || selectedPoses.length === 0) return;

    // 检查配额是否足够
    const remainingQuota = user?.quota_remaining ?? 0;
    const requiredQuota = selectedPoses.length;

    if (remainingQuota < requiredQuota) {
      setShowQuotaAlert(true);
      return;
    }

    setIsSubmitting(true);

    try {
      const task = await createTask({
        model_id: selectedModel.id,
        provider: selectedProvider,
        clothing_image_url: clothesImageUrl,
        poses: selectedPoses,
        settings: {},
      });

      // 跳转到进度页面
      navigate(`/progress/${task.id}`);
    } catch (error) {
      alert(
        error instanceof Error ? error.message : '创建任务失败，请重试'
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-[calc(100vh-80px)] overflow-hidden">
      <div className="flex h-full flex-col lg:flex-row gap-8 py-6">
        {/* Left Section: Inputs */}
        <div className="flex-1 overflow-y-auto space-y-8 pr-4 custom-scrollbar">
          {/* Step 1: Choose Model */}
          <section className="space-y-4">
            <div className="flex items-center gap-3">
              <span className="w-8 h-8 rounded-full bg-taobao-orange text-white flex items-center justify-center font-bold">
                1
              </span>
              <h2 className="text-xl font-bold text-gray-900">选择模特</h2>
            </div>
            <div className="flex gap-4 overflow-x-auto pb-4 custom-scrollbar">
              {models.map((model) => (
                <div
                  key={model.id}
                  onClick={() => setSelectedModel(model)}
                  className={`flex-shrink-0 w-32 cursor-pointer group transition-all ${
                    selectedModel?.id === model.id
                      ? 'scale-105'
                      : 'opacity-70 grayscale hover:grayscale-0 hover:opacity-100'
                  }`}
                >
                  <div
                    className={`aspect-[3/4] rounded-xl overflow-hidden border-2 mb-2 ${
                      selectedModel?.id === model.id
                        ? 'border-taobao-orange ring-4 ring-orange-50'
                        : 'border-gray-100'
                    }`}
                  >
                    <img
                      src={model.image_url}
                      alt={model.name}
                      className="w-full h-full object-cover"
                    />
                  </div>
                  <p
                    className={`text-xs text-center truncate ${
                      selectedModel?.id === model.id
                        ? 'text-taobao-orange font-bold'
                        : 'text-gray-500'
                    }`}
                  >
                    {model.name}
                  </p>
                </div>
              ))}
            </div>
          </section>

          {/* Step 2: Upload Clothes */}
          <section className="space-y-4">
            <div className="flex items-center gap-3">
              <span className="w-8 h-8 rounded-full bg-taobao-orange text-white flex items-center justify-center font-bold">
                2
              </span>
              <h2 className="text-xl font-bold text-gray-900">上传衣服</h2>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div
                className={`relative aspect-square rounded-2xl border-2 border-dashed transition-all flex flex-col items-center justify-center p-6 text-center ${
                  clothesImage
                    ? 'border-taobao-orange bg-orange-50'
                    : 'border-gray-200 hover:border-taobao-orange bg-white'
                }`}
              >
                {!clothesImage ? (
                  <>
                    <div className="w-16 h-16 bg-orange-50 rounded-full flex items-center justify-center text-taobao-orange mb-4">
                      <ArrowRight className="w-8 h-8" />
                    </div>
                    <p className="text-sm font-medium text-gray-700">
                      点击或拖拽上传衣服平铺图
                    </p>
                    <p className="text-xs text-gray-400 mt-1">
                      支持 PNG, JPG, WebP (最高 10MB)
                    </p>
                    <input
                      type="file"
                      className="absolute inset-0 opacity-0 cursor-pointer"
                      onChange={handleFileChange}
                      accept="image/*"
                      disabled={isUploading}
                    />
                  </>
                ) : (
                  <div className="relative w-full h-full group">
                    <img
                      src={clothesImage}
                      alt="Uploaded"
                      className="w-full h-full object-contain rounded-lg"
                    />
                    {isUploading && (
                      <div className="absolute inset-0 bg-white/80 flex items-center justify-center rounded-lg">
                        <div className="text-center">
                          <div className="w-8 h-8 border-4 border-taobao-orange border-t-transparent rounded-full animate-spin mx-auto mb-2"></div>
                          <p className="text-xs text-gray-600">上传中...</p>
                        </div>
                      </div>
                    )}
                    {!isUploading && clothesImageUrl && (
                      <div className="absolute bottom-2 left-2 bg-green-500 text-white text-xs px-2 py-1 rounded-full">
                        上传成功
                      </div>
                    )}
                    <button
                      onClick={() => {
                        setClothesImage(null);
                        setClothesImageUrl(null);
                      }}
                      className="absolute top-2 right-2 p-1.5 bg-red-500 text-white rounded-full shadow-lg opacity-0 group-hover:opacity-100 transition-opacity"
                      disabled={isUploading}
                    >
                      ✕
                    </button>
                  </div>
                )}
              </div>
              <div className="hidden sm:block bg-gray-50 rounded-2xl p-6 border border-gray-100">
                <h4 className="text-sm font-semibold mb-3">上传建议</h4>
                <ul className="text-xs text-gray-500 space-y-2">
                  <li className="flex gap-2">
                    <span>✅</span> 使用背景简单的平铺图效果更佳
                  </li>
                  <li className="flex gap-2">
                    <span>✅</span> 确保光线均匀，无大面积褶皱
                  </li>
                  <li className="flex gap-2">
                    <span>✅</span> 尽量避免衣服上有遮挡物（如吊牌）
                  </li>
                </ul>
                <div className="mt-6 p-3 bg-white rounded-xl border border-gray-100 flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-gray-100 flex items-center justify-center text-lg">
                    💡
                  </div>
                  <div className="text-[10px] leading-tight text-gray-400">
                    <span className="font-bold text-gray-600">智能抠图:</span>{' '}
                    系统将自动识别并优化您的衣服轮廓
                  </div>
                </div>
              </div>
            </div>

            {/* Recent Images */}
            {recentImages.length > 0 && (
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-sm">
                  <Clock className="w-4 h-4 text-gray-400" />
                  <h3 className="font-medium text-gray-700">最近上传</h3>
                </div>
                <div className="flex gap-3 overflow-x-auto pb-2">
                  {recentImages.map((image) => (
                    <div
                      key={image.url}
                      onClick={() => selectRecentImage(image)}
                      className={`flex-shrink-0 w-20 h-20 rounded-lg overflow-hidden border-2 cursor-pointer transition-all group ${
                        clothesImageUrl === image.url
                          ? 'border-taobao-orange ring-2 ring-orange-100'
                          : 'border-gray-200 hover:border-gray-300'
                      }`}
                    >
                      <img
                        src={image.url}
                        alt={image.filename}
                        className="w-full h-full object-cover"
                      />
                    </div>
                  ))}
                </div>
              </div>
            )}
          </section>
        </div>

        {/* Right Section: Config & Summary */}
        <div className="w-full lg:w-96 flex flex-col gap-6">
          {/* AI Model Provider Selection */}
          <section className="bg-white p-6 rounded-2xl shadow-sm border border-gray-100">
            <div className="flex items-center gap-3 mb-4">
              <span className="w-8 h-8 rounded-full bg-taobao-orange text-white flex items-center justify-center font-bold">
                3
              </span>
              <h2 className="text-xl font-bold text-gray-900">选择AI模型</h2>
            </div>
            <div className="grid grid-cols-2 gap-2">
              {MODEL_PROVIDERS.map((provider) => (
                <div
                  key={provider.id}
                  onClick={() => setSelectedProvider(provider.id)}
                  className={`p-3 rounded-xl border-2 cursor-pointer transition-all text-center ${
                    selectedProvider === provider.id
                      ? 'border-taobao-orange bg-orange-50'
                      : 'border-gray-100 bg-gray-50 hover:border-gray-200'
                  }`}
                >
                  <span className="text-2xl block mb-1">{provider.icon}</span>
                  <span className={`text-xs font-bold block ${
                    selectedProvider === provider.id ? 'text-taobao-orange' : 'text-gray-600'
                  }`}>
                    {provider.name}
                  </span>
                </div>
              ))}
            </div>
            <p className="text-xs text-gray-400 mt-3 text-center">
              {MODEL_PROVIDERS.find(p => p.id === selectedProvider)?.description}
            </p>
          </section>

          <section className="bg-white p-6 rounded-2xl shadow-sm border border-gray-100 flex-1 flex flex-col">
            <div className="flex items-center gap-3 mb-6">
              <span className="w-8 h-8 rounded-full bg-gray-400 text-white flex items-center justify-center font-bold">
                4
              </span>
              <h2 className="text-xl font-bold text-gray-900">选择姿势</h2>
            </div>

            <div className="grid grid-cols-2 gap-3 flex-1 overflow-y-auto pr-1">
              {POSES.map((pose) => (
                <div
                  key={pose.id}
                  onClick={() => togglePose(pose.id)}
                  className={`p-4 rounded-xl border-2 cursor-pointer transition-all text-center flex flex-col items-center justify-center gap-2 relative ${
                    selectedPoses.includes(pose.id)
                      ? 'border-taobao-orange bg-orange-50 text-taobao-orange'
                      : 'border-gray-50 bg-gray-50 text-gray-400 hover:border-gray-200'
                  }`}
                >
                  <span className="text-2xl">{pose.icon}</span>
                  <span className="text-xs font-medium">{pose.label}</span>
                  {selectedPoses.includes(pose.id) && (
                    <div className="absolute top-2 right-2">
                      <div className="w-4 h-4 bg-taobao-orange rounded-full flex items-center justify-center">
                        <Check className="w-3 h-3 text-white" />
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>

            <div className="mt-8 pt-6 border-t border-gray-100">
              <div className="flex justify-between text-sm mb-4">
                <span className="text-gray-500">消耗配额</span>
                <span className="font-bold">{selectedPoses.length} 点</span>
              </div>
              <button
                disabled={!selectedModel || !clothesImageUrl || selectedPoses.length === 0 || isSubmitting || isUploading}
                onClick={handleGenerate}
                className={`w-full py-4 rounded-xl font-bold text-lg shadow-lg shadow-orange-100 transition-all ${
                  !selectedModel || !clothesImageUrl || selectedPoses.length === 0 || isUploading
                    ? 'bg-gray-200 text-gray-400 cursor-not-allowed'
                    : 'bg-taobao-orange text-white hover:bg-orange-600 transform hover:-translate-y-1'
                }`}
              >
                {isSubmitting ? '创建中...' : isUploading ? '上传中...' : '🚀 开始生成'}
              </button>
            </div>
          </section>
        </div>
      </div>

      {/* 配额不足提示 */}
      {showQuotaAlert && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl p-8 max-w-md w-full shadow-2xl">
            <div className="w-16 h-16 bg-orange-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <AlertCircle className="w-8 h-8 text-taobao-orange" />
            </div>
            <h3 className="text-xl font-bold text-gray-900 text-center mb-2">
              配额不足
            </h3>
            <p className="text-gray-600 text-center mb-6">
              您的剩余配额为 <span className="font-bold text-taobao-orange">{user?.quota_remaining || 0}</span> 次，
              当前操作需要 <span className="font-bold">{selectedPoses.length}</span> 次。
            </p>
            <div className="flex gap-3">
              <button
                onClick={() => setShowQuotaAlert(false)}
                className="flex-1 py-3 bg-gray-100 text-gray-700 font-semibold rounded-xl hover:bg-gray-200 transition-colors"
              >
                取消
              </button>
              <button
                onClick={() => {
                  setShowQuotaAlert(false);
                  navigate('/payment?redirect=/studio');
                }}
                className="flex-1 py-3 bg-taobao-orange text-white font-semibold rounded-xl hover:bg-orange-600 transition-colors"
              >
                前去充值
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
