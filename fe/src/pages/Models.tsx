import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload, Search, Edit, Trash2, Crown } from 'lucide-react';
import { useModelStore } from '@/stores';
import { MODEL_CATEGORIES } from '@/constants';
import { isValidImageFile, readFileAsDataURL } from '@/lib/utils';

export function Models() {
  const navigate = useNavigate();
  const { models, createModel, updateModel, deleteModel, fetchModels } =
    useModelStore();

  const [selectedCategory, setSelectedCategory] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [newModelName, setNewModelName] = useState('');
  const [uploadImage, setUploadImage] = useState<string | null>(null);
  const [isUploading, setIsUploading] = useState(false);

  useEffect(() => {
    fetchModels();
  }, [fetchModels]);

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

    try {
      const dataUrl = await readFileAsDataURL(file);
      setUploadImage(dataUrl);
    } catch (error) {
      alert('读取图片失败，请重试');
    }
  };

  const handleUpload = async () => {
    if (!newModelName.trim() || !uploadImage) {
      alert('请填写模特名称并上传图片');
      return;
    }

    setIsUploading(true);

    try {
      await createModel({
        name: newModelName.trim(),
        image_url: uploadImage,
        category: selectedCategory === 'all' ? undefined : selectedCategory,
      });

      // 重置表单
      setNewModelName('');
      setUploadImage(null);
      setShowUploadModal(false);
    } catch (error) {
      alert(error instanceof Error ? error.message : '上传失败，请重试');
    } finally {
      setIsUploading(false);
    }
  };

  const handleSetDefault = async (modelId: number) => {
    try {
      await updateModel(modelId, { is_default: true });
    } catch (error) {
      alert('设置失败，请重试');
    }
  };

  const handleDelete = async (modelId: number) => {
    if (!confirm('确定要删除这个模特吗？')) return;

    try {
      await deleteModel(modelId);
    } catch (error) {
      alert('删除失败，请重试');
    }
  };

  const filteredModels = models.filter((model) => {
    const matchesCategory =
      selectedCategory === 'all' ||
      model.category === selectedCategory ||
      (selectedCategory === 'active' && model.is_default);
    const matchesSearch =
      model.name.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCategory && matchesSearch;
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-20">
      <div className="py-8 space-y-8">
        {/* Header Actions */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
          <div className="flex flex-col gap-2">
            <h1 className="text-2xl font-bold text-gray-900">模特库管理</h1>
            <div className="flex gap-2">
              <span className="px-3 py-1 bg-orange-50 text-taobao-orange text-[10px] font-bold rounded-full border border-orange-100">
                已托管 {models.length} 位模特
              </span>
              <span className="px-3 py-1 bg-blue-50 text-blue-500 text-[10px] font-bold rounded-full border border-blue-100">
                本月上传剩余 8/20
              </span>
            </div>
          </div>

          <div className="flex gap-3 w-full sm:w-auto">
            <div className="relative flex-1 sm:w-64">
              <input
                type="text"
                placeholder="搜索模特姓名..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-10 pr-4 py-2 bg-white border border-gray-200 rounded-lg text-sm focus:ring-2 focus:ring-taobao-orange outline-none"
              />
              <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            </div>
            <button
              onClick={() => setShowUploadModal(true)}
              className="px-6 py-2 bg-taobao-orange text-white font-semibold rounded-lg hover:bg-orange-600 transition-colors whitespace-nowrap flex items-center gap-2"
            >
              <Upload className="w-4 h-4" />
              上传新模特
            </button>
          </div>
        </div>

        {/* Filters */}
        <div className="flex gap-4 border-b border-gray-100 pb-2 overflow-x-auto no-scrollbar">
          {MODEL_CATEGORIES.map((cat) => (
            <button
              key={cat.id}
              onClick={() => setSelectedCategory(cat.id)}
              className={`px-4 py-2 text-sm whitespace-nowrap ${
                selectedCategory === cat.id
                  ? 'text-taobao-orange border-b-2 border-taobao-orange font-bold'
                  : 'text-gray-500 hover:text-gray-900'
              }`}
            >
              {cat.label}
            </button>
          ))}
        </div>

        {/* Models Grid */}
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6">
          {filteredModels.map((model) => (
            <div
              key={model.id}
              className="group bg-white rounded-2xl border border-gray-100 overflow-hidden hover:shadow-xl transition-all hover:-translate-y-1"
            >
              <div className="relative aspect-[3/4]">
                <img
                  src={model.image_url}
                  alt={model.name}
                  className="w-full h-full object-cover"
                />
                {model.is_default && (
                  <div className="absolute top-3 left-3 px-2 py-0.5 bg-taobao-orange text-white text-[10px] font-bold rounded shadow-sm flex items-center gap-1">
                    <Crown className="w-3 h-3" />
                    默认模特
                  </div>
                )}
                <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center gap-3">
                  <button
                    onClick={() => navigate('/studio')}
                    className="p-2 bg-white rounded-full text-gray-900 hover:bg-taobao-orange hover:text-white transition-all scale-75 group-hover:scale-100"
                    title="使用此模特"
                  >
                    <Edit className="w-5 h-5" />
                  </button>
                  <button
                    onClick={() => handleDelete(model.id)}
                    className="p-2 bg-white rounded-full text-red-500 hover:bg-red-500 hover:text-white transition-all scale-75 group-hover:scale-100"
                    title="删除模特"
                  >
                    <Trash2 className="w-5 h-5" />
                  </button>
                </div>
              </div>
              <div className="p-4">
                <h3 className="font-bold text-gray-900 truncate">{model.name}</h3>
                <div className="flex justify-between items-center mt-1">
                  <span className="text-[10px] text-gray-400">
                    {model.category || '未分类'}
                  </span>
                  {!model.is_default && (
                    <button
                      onClick={() => handleSetDefault(model.id)}
                      className="text-[10px] text-taobao-orange font-bold hover:underline"
                    >
                      设为默认
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}

          {/* Add Placeholder Card */}
          <div
            onClick={() => setShowUploadModal(true)}
            className="aspect-[3/4] bg-gray-50 border-2 border-dashed border-gray-200 rounded-2xl flex flex-col items-center justify-center gap-4 text-gray-400 hover:border-taobao-orange hover:text-taobao-orange cursor-pointer transition-all"
          >
            <div className="w-16 h-16 bg-white rounded-full shadow-sm flex items-center justify-center text-3xl font-light">
              +
            </div>
            <p className="font-bold text-sm">上传新模特素材</p>
          </div>
        </div>
      </div>

      {/* Upload Modal */}
      {showUploadModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl p-6 max-w-md w-full">
            <h2 className="text-xl font-bold mb-4">上传新模特</h2>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  模特名称
                </label>
                <input
                  type="text"
                  value={newModelName}
                  onChange={(e) => setNewModelName(e.target.value)}
                  placeholder="例如: 夏季女模 - Sophia"
                  className="input"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  模特图片
                </label>
                <div
                  className={`relative aspect-[3/4] rounded-xl border-2 border-dashed transition-all flex flex-col items-center justify-center p-6 text-center ${
                    uploadImage
                      ? 'border-taobao-orange bg-orange-50'
                      : 'border-gray-200 hover:border-taobao-orange bg-white'
                  }`}
                >
                  {!uploadImage ? (
                    <>
                      <Upload className="w-12 h-12 text-gray-400 mb-4" />
                      <p className="text-sm font-medium text-gray-700">
                        点击上传模特图片
                      </p>
                      <p className="text-xs text-gray-400 mt-1">
                        支持 PNG, JPG, WebP (最高 10MB)
                      </p>
                      <input
                        type="file"
                        className="absolute inset-0 opacity-0 cursor-pointer"
                        onChange={handleFileChange}
                        accept="image/*"
                      />
                    </>
                  ) : (
                    <div className="relative w-full h-full">
                      <img
                        src={uploadImage}
                        alt="Preview"
                        className="w-full h-full object-contain rounded-lg"
                      />
                      <button
                        onClick={() => setUploadImage(null)}
                        className="absolute top-2 right-2 p-1 bg-red-500 text-white rounded-full"
                      >
                        ✕
                      </button>
                    </div>
                  )}
                </div>
              </div>

              <div className="flex gap-3 pt-4">
                <button
                  onClick={() => {
                    setShowUploadModal(false);
                    setNewModelName('');
                    setUploadImage(null);
                  }}
                  className="flex-1 py-3 bg-gray-100 text-gray-700 font-semibold rounded-lg hover:bg-gray-200 transition-colors"
                  disabled={isUploading}
                >
                  取消
                </button>
                <button
                  onClick={handleUpload}
                  disabled={!newModelName.trim() || !uploadImage || isUploading}
                  className="flex-1 py-3 bg-taobao-orange text-white font-semibold rounded-lg hover:bg-orange-600 transition-colors disabled:bg-gray-300 disabled:text-gray-500 disabled:cursor-not-allowed"
                >
                  {isUploading ? '上传中...' : '确认上传'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
