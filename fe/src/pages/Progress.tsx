import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { X } from 'lucide-react';
import { useTaskStore } from '@/stores';
import { POSES } from '@/constants';

export function Progress() {
  const { taskId } = useParams<{ taskId: string }>();
  const navigate = useNavigate();
  const { currentTask, getTask } = useTaskStore();

  const [progress, setProgress] = useState(0);

  useEffect(() => {
    if (!taskId) return;

    // 获取任务详情
    getTask(Number(taskId)).catch(() => {
      // 任务不存在，跳转回工作台
      navigate('/');
    });

    // 轮询任务进度
    const interval = setInterval(async () => {
      try {
        const task = await getTask(Number(taskId));
        setProgress(task.progress);

        // 如果任务完成或失败，跳转到结果页
        if (task.status === 'completed') {
          clearInterval(interval);
          navigate(`/results/${taskId}`);
        } else if (task.status === 'failed') {
          clearInterval(interval);
          alert(`任务失败: ${task.error_message || '未知错误'}`);
          navigate('/');
        }
      } catch {
        clearInterval(interval);
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [taskId, getTask, navigate]);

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

  const selectedPoses = POSES.filter((pose) =>
    currentTask.poses.includes(pose.id)
  );
  const completedCount = Math.floor((progress / 100) * selectedPoses.length);

  return (
    <div className="min-h-screen bg-gradient-to-b from-orange-50 to-white flex items-center justify-center p-4">
      <button
        onClick={() => navigate('/studio')}
        className="absolute top-6 right-6 p-2 bg-white rounded-full shadow-lg hover:shadow-xl transition-shadow"
        title="取消任务"
      >
        <X className="w-6 h-6 text-gray-500" />
      </button>

      <div className="max-w-md w-full text-center">
        {/* AI魔法效果插图 */}
        <div className="mb-8">
          <div className="w-32 h-32 mx-auto bg-gradient-to-br from-taobao-orange to-orange-400 rounded-full flex items-center justify-center shadow-2xl shadow-orange-200 animate-pulse">
            <span className="text-6xl">✨</span>
          </div>
        </div>

        <h1 className="text-2xl font-bold text-gray-900 mb-2">
          正在生成多姿势展示图...
        </h1>
        <p className="text-gray-600 mb-8">
          AI正在努力工作中，请稍候片刻
        </p>

        {/* 进度条 */}
        <div className="mb-8">
          <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
            <div
              className="h-full bg-taobao-orange transition-all duration-500 ease-out"
              style={{ width: `${progress}%` }}
            />
          </div>
          <p className="text-sm text-gray-500 mt-2">{progress}%</p>
        </div>

        {/* 缩略图插槽 */}
        <div className="grid grid-cols-4 gap-3 mb-8">
          {selectedPoses.map((pose, index) => {
            const isCompleted = index < completedCount;
            const isProcessing = index === completedCount;
            const isWaiting = index > completedCount;

            return (
              <div
                key={pose.id}
                className="aspect-[3/4] rounded-xl overflow-hidden bg-gray-100 relative"
              >
                {isCompleted ? (
                  <div className="w-full h-full bg-green-100 flex items-center justify-center">
                    <span className="text-green-600 text-2xl">✓</span>
                  </div>
                ) : isProcessing ? (
                  <div className="w-full h-full bg-orange-100 flex items-center justify-center">
                    <div className="w-6 h-6 border-2 border-taobao-orange border-t-transparent rounded-full animate-spin" />
                  </div>
                ) : (
                  <div className="w-full h-full bg-gray-100 flex items-center justify-center">
                    <span className="text-gray-400 text-2xl">⏸</span>
                  </div>
                )}
                <div className="absolute bottom-1 left-0 right-0 text-center">
                  <span className="text-[10px] text-gray-500 bg-white/80 px-1 rounded">
                    {pose.label}
                  </span>
                </div>
              </div>
            );
          })}
        </div>

        {/* 预计剩余时间 */}
        <div className="text-sm text-gray-500">
          <span>⏱ 预计剩余时间: 约{Math.ceil((100 - progress) / 10)}秒</span>
        </div>

        {/* 提示信息 */}
        <div className="mt-6 p-4 bg-white rounded-xl shadow-sm">
          <p className="text-xs text-gray-500">
            💡 <span className="font-medium text-gray-700">小贴士:</span>{' '}
            生成完成后可单独下载或打包下载全部图片
          </p>
        </div>
      </div>
    </div>
  );
}
