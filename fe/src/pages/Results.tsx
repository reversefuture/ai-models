import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Download, Share2, ArrowRight, RefreshCw } from 'lucide-react';
import { useTaskStore, useModelStore } from '@/stores';
import { downloadFile } from '@/lib/utils';

export function Results() {
  const { taskId } = useParams<{ taskId: string }>();
  const navigate = useNavigate();
  const { currentTask, getTask } = useTaskStore();
  const { models } = useModelStore();

  const [selectedIds, setSelectedIds] = useState<number[]>([]);

  useEffect(() => {
    if (!taskId) return;
    getTask(Number(taskId)).catch(() => {
      navigate('/');
    });
  }, [taskId, getTask, navigate]);

  const toggleSelect = (id: number) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const handleDownloadAll = () => {
    // TODO: 实现打包下载
    alert('打包下载功能开发中...');
  };

  const handleShare = () => {
    // TODO: 实现分享功能
    alert('分享功能开发中...');
  };

  if (!currentTask) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-taobao-orange border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-gray-600">加载中...</p>
        </div>
      </div>
    );
  }

  const model = models.find((m) => m.id === currentTask.model_id);
  const results = currentTask.results || [];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-32">
      <div className="py-8 space-y-8">
        {/* Header Success Banner */}
        <div className="bg-green-50 border border-green-100 p-6 rounded-2xl flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 bg-green-500 text-white rounded-full flex items-center justify-center text-2xl shadow-lg shadow-green-100">
              ✓
            </div>
            <div>
              <h1 className="text-xl font-bold text-gray-900">
                换装成功！已为您生成 {results.length} 张高质量效果图
              </h1>
              <p className="text-sm text-green-700">
                您可以直接下载，或进入编辑器进行光影微调。
              </p>
            </div>
          </div>
          <button
            onClick={() => navigate('/studio')}
            className="px-4 py-2 text-sm font-semibold text-gray-500 hover:text-gray-900"
          >
            再次尝试
          </button>
        </div>

        <div className="flex flex-col lg:flex-row gap-8">
          {/* Main Gallery */}
          <div className="flex-1 space-y-6">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold">生成结果预览</h2>
              <div className="flex gap-2">
                <button
                  onClick={() => setSelectedIds(results.map((r) => r.id))}
                  className="text-xs text-taobao-orange font-medium"
                >
                  全选
                </button>
                <span className="text-gray-200">|</span>
                <button
                  onClick={() => setSelectedIds([])}
                  className="text-xs text-gray-400 font-medium"
                >
                  取消选择
                </button>
              </div>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-4 gap-4">
              {results.map((item) => (
                <div
                  key={item.id}
                  className={`relative group bg-white rounded-xl overflow-hidden border-2 transition-all ${
                    selectedIds.includes(item.id)
                      ? 'border-taobao-orange ring-4 ring-orange-50 scale-[0.98]'
                      : 'border-gray-100 hover:shadow-xl'
                  }`}
                >
                  <div className="aspect-[3/4] overflow-hidden bg-gray-50">
                    <img
                      src={item.image_url}
                      alt="result"
                      className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-110"
                    />
                  </div>

                  <div className="absolute top-2 left-2">
                    <span className="px-2 py-0.5 bg-black bg-opacity-40 backdrop-blur-md text-white text-[10px] rounded uppercase font-bold tracking-wider">
                      {item.pose}
                    </span>
                  </div>

                  <div
                    onClick={() => toggleSelect(item.id)}
                    className="absolute top-2 right-2 cursor-pointer"
                  >
                    <div
                      className={`w-6 h-6 rounded-full border-2 flex items-center justify-center transition-all ${
                        selectedIds.includes(item.id)
                          ? 'bg-taobao-orange border-taobao-orange'
                          : 'bg-white bg-opacity-50 border-white'
                      }`}
                    >
                      {selectedIds.includes(item.id) && (
                        <span className="text-white text-xs">✓</span>
                      )}
                    </div>
                  </div>

                  <div className="absolute bottom-0 inset-x-0 p-3 bg-gradient-to-t from-black/60 to-transparent translate-y-full group-hover:translate-y-0 transition-transform flex gap-2">
                    <button
                      onClick={() => downloadFile(item.image_url, `result-${item.pose}.jpg`)}
                      className="flex-1 py-1.5 bg-taobao-orange text-white text-[10px] font-bold rounded hover:bg-orange-600 transition-colors"
                    >
                      下载
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Sidebar Comparison */}
          <div className="w-full lg:w-72 space-y-6">
            <div className="bg-white p-6 rounded-2xl shadow-sm border border-gray-100">
              <h3 className="text-sm font-bold mb-4">参考对比</h3>
              <div className="space-y-4">
                <div>
                  <p className="text-[10px] text-gray-400 mb-1">原始衣服图</p>
                  <img
                    src={currentTask.clothing_image_url}
                    className="w-full aspect-[3/4] object-cover rounded-lg border border-gray-100"
                  />
                </div>
                <div className="flex justify-center text-gray-300">
                  <ArrowRight className="w-4 h-4" />
                </div>
                <div>
                  <p className="text-[10px] text-gray-400 mb-1">选定模特</p>
                  {model && (
                    <img
                      src={model.image_url}
                      className="w-full aspect-[3/4] object-cover rounded-lg border border-gray-100"
                    />
                  )}
                </div>
              </div>
            </div>

            <div className="bg-gray-900 p-6 rounded-2xl text-white">
              <h3 className="text-sm font-bold mb-2">💡 AI 运营助手提示</h3>
              <p className="text-xs text-gray-400 leading-relaxed">
                检测到本组衣服色彩明快，建议在发布详情页时，首图使用"正面直立"姿势，搭配亮调滤镜。
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Persistent Action Bar */}
      <div className="fixed bottom-0 left-0 right-0 bg-white border-t border-gray-100 p-4 shadow-[0_-10px_30px_rgba(0,0,0,0.05)] z-40">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="text-sm">
            已选中{' '}
            <span className="font-bold text-taobao-orange">{selectedIds.length}</span> /{' '}
            {results.length} 张图片
          </div>
          <div className="flex gap-3 w-full sm:w-auto">
            <button
              onClick={handleShare}
              className="flex-1 sm:flex-initial px-8 py-3 bg-gray-100 text-gray-700 font-semibold rounded-xl hover:bg-gray-200 transition-colors flex items-center justify-center gap-2"
            >
              <Share2 className="w-4 h-4" />
              分享链接
            </button>
            <button
              onClick={handleDownloadAll}
              className="flex-1 sm:flex-initial px-8 py-3 bg-taobao-orange text-white font-bold rounded-xl shadow-lg shadow-orange-100 hover:bg-orange-600 transition-all flex items-center justify-center gap-2"
            >
              <Download className="w-5 h-5" />
              打包下载全部 (ZIP)
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
