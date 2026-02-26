import { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Download, Sparkles } from 'lucide-react';
import { useModelStore, useTaskStore } from '@/stores';
import { formatDate } from '@/lib/utils';

export function Dashboard() {
  const navigate = useNavigate();
  const { models, fetchModels } = useModelStore();
  const { tasks, fetchTasks } = useTaskStore();

  useEffect(() => {
    fetchModels();
    fetchTasks();
  }, [fetchModels, fetchTasks]);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-24">
      <div className="py-6 space-y-8">
        {/* Welcome Section */}
        <div className="flex justify-between items-end">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">工作台</h1>
            <p className="text-gray-500 mt-1">今天想为哪件新款衣服生成模特图？</p>
          </div>
          <button
            onClick={() => navigate('/studio')}
            className="hidden sm:flex items-center px-6 py-3 bg-taobao-orange text-white font-semibold rounded-lg shadow-lg shadow-orange-200 hover:bg-orange-600 transition-all transform hover:scale-105"
          >
            <Sparkles className="w-4 h-4 mr-2" />
            开始新换装
          </button>
        </div>

        {/* Dashboard Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Left: My Models */}
          <div className="lg:col-span-1 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-gray-800">我的模特</h2>
              <button
                onClick={() => navigate('/models')}
                className="text-sm text-taobao-orange font-medium hover:underline"
              >
                管理全部
              </button>
            </div>
            <div className="bg-white p-6 rounded-2xl shadow-sm border border-gray-100">
              <div className="grid grid-cols-3 gap-4">
                {models.slice(0, 5).map((model) => (
                  <div
                    key={model.id}
                    className="flex flex-col items-center gap-2 group cursor-pointer"
                    onClick={() => navigate('/studio')}
                  >
                    <div className="relative w-16 h-16 rounded-full overflow-hidden border-2 border-transparent group-hover:border-taobao-orange transition-all">
                      <img
                        src={model.image_url}
                        alt={model.name}
                        className="w-full h-full object-cover"
                      />
                      {model.is_default && (
                        <div className="absolute bottom-0 left-0 right-0 bg-taobao-orange text-white text-[8px] text-center py-0.5">
                          默认
                        </div>
                      )}
                    </div>
                    <span className="text-[10px] text-gray-500 text-center truncate w-full">
                      {model.name}
                    </span>
                  </div>
                ))}
                <div
                  onClick={() => navigate('/models')}
                  className="flex flex-col items-center gap-2 cursor-pointer"
                >
                  <div className="w-16 h-16 rounded-full bg-gray-50 border-2 border-dashed border-gray-200 flex items-center justify-center text-gray-400 hover:border-taobao-orange hover:text-taobao-orange transition-all">
                    <span className="text-2xl">+</span>
                  </div>
                  <span className="text-[10px] text-gray-500">添加</span>
                </div>
              </div>
            </div>

            {/* Quick Stats */}
            <div className="bg-orange-50 p-6 rounded-2xl border border-orange-100">
              <h3 className="text-sm font-semibold text-taobao-orange mb-4">
                本月数据概览
              </h3>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <p className="text-xs text-gray-500">已生成图片</p>
                  <p className="text-xl font-bold">{tasks.length * 8}</p>
                </div>
                <div>
                  <p className="text-xs text-gray-500">节省成本约</p>
                  <p className="text-xl font-bold">
                    ¥{(tasks.length * 0.5).toFixed(1)}k
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Right: Recent Generations */}
          <div className="lg:col-span-2 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-gray-800">最近生成</h2>
              <button
                onClick={() => navigate('/results/1')}
                className="text-sm text-gray-400 font-medium hover:text-taobao-orange"
              >
                查看历史
              </button>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {tasks.length === 0 ? (
                <div className="md:col-span-2 py-20 bg-gray-50 border-2 border-dashed border-gray-100 rounded-2xl flex flex-col items-center justify-center text-gray-400">
                  <span className="text-4xl mb-4">🎨</span>
                  <p>暂无记录，快去开启你的第一场换装秀吧</p>
                  <button
                    onClick={() => navigate('/studio')}
                    className="mt-4 px-6 py-2 bg-taobao-orange text-white rounded-lg hover:bg-orange-600 transition-colors"
                  >
                    开始换装
                  </button>
                </div>
              ) : (
                tasks.slice(0, 4).map((task) => (
                  <div
                    key={task.id}
                    className="bg-white p-4 rounded-2xl border border-gray-100 shadow-sm hover:shadow-md transition-all group"
                  >
                    <div className="flex gap-3 mb-4">
                      <div className="relative flex-1 aspect-[3/4] rounded-lg overflow-hidden bg-gray-50">
                        <img
                          src={task.clothing_image_url}
                          alt="Clothing"
                          className="w-full h-full object-cover"
                        />
                        <div className="absolute top-2 left-2 px-2 py-0.5 bg-black bg-opacity-50 text-white text-[10px] rounded">
                          原图
                        </div>
                      </div>
                      <div className="flex items-center justify-center text-gray-300">
                        <ArrowRight className="w-6 h-6" />
                      </div>
                      <div className="relative flex-1 aspect-[3/4] rounded-lg overflow-hidden bg-gray-50 flex items-center justify-center text-gray-400">
                        <span className="text-sm">
                          {task.status === 'completed'
                            ? '生成完成'
                            : task.status === 'processing'
                              ? '生成中...'
                              : '等待中'}
                        </span>
                      </div>
                    </div>
                    <div className="flex justify-between items-center">
                      <div>
                        <p className="text-sm font-medium">
                          {task.poses.length} 姿势展示图
                        </p>
                        <p className="text-xs text-gray-400">
                          {formatDate(task.created_at)}
                        </p>
                      </div>
                      <button
                        onClick={() => navigate(`/results/${task.id}`)}
                        className="p-2 bg-gray-50 rounded-lg text-gray-400 group-hover:text-taobao-orange transition-colors"
                        title="查看结果"
                      >
                        <Download className="w-5 h-5" />
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Floating Action Button (Mobile) */}
      <div className="fixed bottom-8 right-8 sm:hidden">
        <button
          onClick={() => navigate('/studio')}
          className="w-14 h-14 bg-taobao-orange text-white rounded-full shadow-2xl flex items-center justify-center"
        >
          <Sparkles className="w-6 h-6" />
        </button>
      </div>
    </div>
  );
}
