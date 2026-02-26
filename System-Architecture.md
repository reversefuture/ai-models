# 系统架构设计文档 - 淘宝智能换装助手

## 文档信息

| 项目 | 内容 |
|------|------|
| 产品名称 | 淘宝智能换装助手 |
| 文档版本 | v1.0 |
| 创建日期 | 2024-01-19 |
| 架构师 | 系统架构团队 |

---

## 1. 架构概述

### 1.1 系统定位

面向淘宝服装店主的B端SaaS应用，提供AI虚拟试衣服务。系统采用前后端分离架构，通过异步任务队列处理AI推理请求，支持高并发访问。

### 1.2 技术栈

| 层级 | 技术选型 | 说明 |
|------|---------|------|
| 前端 | React 18 + TypeScript | UI框架 |
| 前端样式 | Tailwind CSS | 原子化CSS |
| 前端状态管理 | Zustand / Jotai | 轻量级状态管理 |
| 前端路由 | React Router v6 | 客户端路由 |
| 前端HTTP | Axios / Fetch API | 请求库 |
| 后端API | FastAPI + Python 3.11+ | 高性能异步框架 |
| 后端ORM | SQLAlchemy 2.0 | 数据库ORM |
| 后端认证 | JWT + OAuth2 | 用户认证 |
| 任务队列 | Celery + Redis | 异步任务处理 |
| AI推理 | PyTorch + Stable Diffusion | 深度学习框架 |
| 对象存储 | Cloudflare R2 (S3兼容API) | 图片存储 |
| 关系数据库 | PostgreSQL 15+ | 主数据存储 |
| 缓存 | Redis 7+ | 缓存和会话 |
| 消息队列 | RabbitMQ / Redis Pub/Sub | 实时通信 |
| 容器化 | Docker + Docker Compose | 容器编排 |
| 反向代理 | Nginx | 负载均衡 |

### 1.3 架构图

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              用户层 (Browser)                               │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                   React 18 + Tailwind CSS 前端应用                    │  │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐         │  │
│  │  │ 工作台  │ │换装工作│ │模型管理│ │结果预览│ │会员中心│         │  │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘         │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└───────────────────────────────────────┬─────────────────────────────────────┘
                                        │ HTTPS/WebSocket
┌───────────────────────────────────────┴─────────────────────────────────────┐
│                              接入层                                         │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                         Nginx 反向代理                                 │  │
│  │           (SSL终止、负载均衡、静态资源、请求路由)                       │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└───────────────────────────────────────┬─────────────────────────────────────┘
                                        │
┌───────────────────────────────────────┴─────────────────────────────────────┐
│                              应用层                                         │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    FastAPI 应用服务 (多实例)                         │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │   │
│  │  │ 用户服务 │ │ 模特服务 │ │ 任务服务 │ │ 配额服务 │ │ 订单服务 │   │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘   │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │   │
│  │  │ 图片服务 │ │ 支付服务 │ │ 通知服务 │ │ 统计服务 │ │ 文件服务 │   │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘   │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└───────────────────────────────────────┬─────────────────────────────────────┘
                                        │
┌───────────────────────────────────────┴─────────────────────────────────────┐
│                              服务层                                         │
│  ┌─────────────────────────────────────┐  ┌─────────────────────────────┐  │
│  │        Celery 任务队列               │  │     Redis 缓存/会话        │  │
│  │  ┌───────────────────────────────┐  │  │  - 用户会话               │  │
│  │  │  换装任务 Worker (GPU实例)     │  │  │  - API响应缓存            │  │
│  │  │  ┌─────────────────────────┐  │  │  │  - 任务状态缓存          │  │
│  │  │  │ Stable Diffusion 推理   │  │  │  │  - 配额缓存              │  │
│  │  │  │ ControlNet              │  │  │  │  - WebSocket连接状态     │  │
│  │  │  │ IDM-VTON                │  │  │  └─────────────────────────────┘  │
│  │  │  └─────────────────────────┘  │  │                                   │
│  │  └───────────────────────────────┘  │  ┌─────────────────────────────┐  │
│  │  ┌───────────────────────────────┐  │  │    PostgreSQL 数据库       │  │
│  │  │  图片处理 Worker (CPU实例)    │  │  │  ┌───────────────────────┐  │  │
│  │  │  - 图片微调 (亮度/对比度)     │  │  │  │ users                 │  │
│  │  │  - 裁剪/水印                 │  │  │  │ models                │  │
│  │  │  - 格式转换                  │  │  │  │ tasks                 │  │
│  │  └───────────────────────────────┘  │  │  │ task_results          │  │
│  │                                       │  │  │ subscriptions         │  │
│  │                                       │  │  │ quotas                │  │
│  │                                       │  │  └───────────────────────┘  │
│  │                                       │  └─────────────────────────────┘  │
│  └─────────────────────────────────────┘                                      │
└───────────────────────────────────────────────────────────────────────────────┘
                                        │
┌───────────────────────────────────────┴─────────────────────────────────────┐
│                              存储层                                         │
│  ┌─────────────────────────────────────┐  ┌─────────────────────────────┐  │
│  │      Cloudflare R2 对象存储         │  │    Cloudflare CDN          │  │
│  │  - 用户上传的模特照片               │  │  - 图片分发加速              │  │
│  │  - 用户上传的衣服照片               │  │  - 全球节点覆盖              │  │
│  │  - AI生成的换装结果                │  │  - 自定义域名支持            │  │
│  │  - 模型权重文件 (备选)             │  │  - 零出口费用                │  │
│  └─────────────────────────────────────┘  └─────────────────────────────┘  │
└───────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. 前端架构

### 2.1 技术栈详情

```json
{
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.20.0",
    "zustand": "^4.4.7",
    "@tanstack/react-query": "^5.12.0",
    "axios": "^1.6.2",
    "tailwindcss": "^3.3.6",
    "lucide-react": "^0.294.0",
    "react-hook-form": "^7.48.2",
    "zod": "^3.22.4",
    "react-dropzone": "^14.2.3",
    "socket.io-client": "^4.6.0"
  },
  "devDependencies": {
    "typescript": "^5.3.3",
    "vite": "^5.0.8",
    "@vitejs/plugin-react": "^4.2.1",
    "eslint": "^8.55.0",
    "prettier": "^3.1.1",
    "tailwind-merge": "^2.2.0",
    "@tailwindcss/forms": "^0.5.7"
  }
}
```

### 2.2 目录结构

```
frontend/
├── public/
│   ├── favicon.ico
│   └── assets/                 # 静态资源
├── src/
│   ├── api/                    # API 请求层
│   │   ├── client.ts           # Axios 实例配置
│   │   ├── auth.ts             # 认证相关 API
│   │   ├── models.ts           # 模特管理 API
│   │   ├── tasks.ts            # 任务相关 API
│   │   └── subscriptions.ts    # 订阅相关 API
│   ├── components/             # 通用组件
│   │   ├── ui/                 # 基础UI组件 (button, input, etc.)
│   │   ├── layout/             # 布局组件
│   │   │   ├── Header.tsx
│   │   │   ├── Sidebar.tsx
│   │   │   └── QuotaDisplay.tsx
│   │   ├── model/              # 模特相关组件
│   │   │   ├── ModelCard.tsx
│   │   │   ├── ModelUploader.tsx
│   │   │   └── ModelGallery.tsx
│   │   ├── task/               # 任务相关组件
│   │   │   ├── TaskWorkspace.tsx
│   │   │   ├── PoseSelector.tsx
│   │   │   ├── ClothingUploader.tsx
│   │   │   ├── ProgressBar.tsx
│   │   │   └── ResultGallery.tsx
│   │   └── image-editor/       # 图片编辑组件
│   │       ├── ImageEditor.tsx
│   │       ├── AdjustmentSliders.tsx
│   │       └── CropTool.tsx
│   ├── hooks/                  # 自定义 Hooks
│   │   ├── useAuth.ts
│   │   ├── useModels.ts
│   │   ├── useTasks.ts
│   │   ├── useWebSocket.ts
│   │   └── useImageUpload.ts
│   ├── stores/                 # 状态管理
│   │   ├── authStore.ts
│   │   ├── modelStore.ts
│   │   ├── taskStore.ts
│   │   └── uiStore.ts
│   ├── types/                  # TypeScript 类型定义
│   │   ├── api.ts
│   │   ├── models.ts
│   │   ├── tasks.ts
│   │   └── user.ts
│   ├── utils/                  # 工具函数
│   │   ├── image.ts            # 图片处理工具
│   │   ├── validation.ts       # 验证工具
│   │   └── format.ts           # 格式化工具
│   ├── pages/                  # 页面组件
│   │   ├── Login.tsx
│   │   ├── Register.tsx
│   │   ├── Dashboard.tsx
│   │   ├── Workspace.tsx
│   │   ├── Results.tsx
│   │   ├── Models.tsx
│   │   ├── Subscription.tsx
│   │   └── Settings.tsx
│   ├── styles/                 # 样式文件
│   │   ├── tailwind.css
│   │   └── globals.css
│   ├── App.tsx
│   ├── main.tsx
│   └── vite-env.d.ts
├── index.html
├── package.json
├── tsconfig.json
├── tailwind.config.js
└── vite.config.ts
```

### 2.3 核心页面路由设计

```typescript
// src/router/index.tsx
const routes = [
  {
    path: '/login',
    component: Login,
    public: true
  },
  {
    path: '/register',
    component: Register,
    public: true
  },
  {
    path: '/',
    component: Layout,
    protected: true,
    children: [
      { path: '', component: Dashboard },
      { path: 'workspace', component: Workspace },
      { path: 'results/:taskId', component: Results },
      { path: 'models', component: Models },
      { path: 'subscription', component: Subscription },
      { path: 'settings', component: Settings }
    ]
  }
];
```

### 2.4 状态管理设计 (Zustand)

```typescript
// src/stores/taskStore.ts
interface TaskState {
  currentTask: Task | null;
  taskHistory: Task[];
  isProcessing: boolean;
  progress: number;
  setCurrentTask: (task: Task) => void;
  updateProgress: (progress: number) => void;
  addTaskToHistory: (task: Task) => void;
}

export const useTaskStore = create<TaskState>((set) => ({
  currentTask: null,
  taskHistory: [],
  isProcessing: false,
  progress: 0,
  setCurrentTask: (task) => set({ currentTask: task }),
  updateProgress: (progress) => set({ progress }),
  addTaskToHistory: (task) => set((state) => ({
    taskHistory: [task, ...state.taskHistory]
  }))
}));
```

### 2.5 WebSocket 实时通信设计

```typescript
// src/hooks/useWebSocket.ts
export function useWebSocket(taskId: string) {
  const [socket, setSocket] = useState<WebSocket | null>(null);
  const { updateProgress } = useTaskStore();

  useEffect(() => {
    const ws = new WebSocket(`wss://api.example.com/ws/tasks/${taskId}`);

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);

      switch (data.type) {
        case 'task.progress':
          updateProgress(data.progress);
          break;
        case 'task.complete':
          // 处理完成
          break;
        case 'task.error':
          // 处理错误
          break;
      }
    };

    setSocket(ws);
    return () => ws.close();
  }, [taskId]);

  return { socket };
}
```

---

## 3. 后端架构

### 3.1 技术栈详情

```
requirements.txt
```

```txt
# FastAPI 核心
fastapi==0.109.0
uvicorn[standard]==0.25.0
pydantic==2.5.3
pydantic-settings==2.1.0

# 数据库
sqlalchemy==2.0.25
asyncpg==0.29.0
alembic==1.13.1

# 认证
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.6

# 任务队列
celery==5.3.6
redis==5.0.1

# AI/ML
torch==2.1.2
torchvision==0.16.2
diffusers==0.25.1
transformers==4.36.2
accelerate==0.25.0
controlnet-aux==0.0.7
opencv-python==4.9.0.80
pillow==10.2.0

# 图片处理
opencv-python-headless==4.9.0.80
albumentations==1.4.0

# 对象存储
oss2==2.18.4
boto3==1.34.23

# 工具库
python-dotenv==1.0.0
httpx==0.26.0
websockets==12.0
loguru==0.7.2

# 监控
prometheus-client==0.19.0
sentry-sdk==1.39.2
```

### 3.2 目录结构

```
backend/
├── app/
│   ├── api/                    # API 路由
│   │   ├── v1/                 # API v1 版本
│   │   │   ├── auth.py         # 认证相关端点
│   │   │   ├── users.py        # 用户管理
│   │   │   ├── models.py       # 模特管理
│   │   │   ├── tasks.py        # 任务管理
│   │   │   ├── results.py      # 结果管理
│   │   │   ├── subscriptions.py # 订阅管理
│   │   │   └── webhook.py      # 支付回调
│   │   └── deps.py             # 依赖注入
│   ├── core/                   # 核心配置
│   │   ├── config.py           # 配置管理
│   │   ├── security.py         # 安全相关 (JWT, 密码哈希)
│   │   ├── logging.py          # 日志配置
│   │   └── redis.py            # Redis 连接
│   ├── models/                 # 数据库模型
│   │   ├── user.py
│   │   ├── model.py
│   │   ├── task.py
│   │   ├── task_result.py
│   │   ├── subscription.py
│   │   └── quota.py
│   ├── schemas/                # Pydantic 模型
│   │   ├── user.py
│   │   ├── model.py
│   │   ├── task.py
│   │   └── subscription.py
│   ├── services/               # 业务逻辑层
│   │   ├── auth_service.py
│   │   ├── model_service.py
│   │   ├── task_service.py
│   │   ├── quota_service.py
│   │   ├── storage_service.py
│   │   └── payment_service.py
│   ├── workers/                # Celery Workers
│   │   ├── celery_app.py       # Celery 配置
│   │   ├── tasks/              # 任务定义
│   │   │   ├── try_on.py       # 换装任务
│   │   │   ├── image_process.py # 图片处理任务
│   │   │   └── cleanup.py      # 清理任务
│   │   └── inference/          # AI 推理模块
│   │       ├── models.py       # 模型加载
│   │       ├── pipelines.py    # 推理管道
│   │       └── processors.py   # 图片处理器
│   ├── db/                     # 数据库相关
│   │   ├── session.py          # 数据库会话
│   │   ├── base.py             # 基类
│   │   └── init_db.py          # 初始化
│   ├── utils/                  # 工具函数
│   │   ├── image.py            # 图片工具
│   │   ├── file.py             # 文件工具
│   │   └── validators.py       # 验证器
│   ├── middleware/             # 中间件
│   │   ├── auth.py             # 认证中间件
│   │   ├── cors.py             # CORS 中间件
│   │   └── rate_limit.py       # 限流中间件
│   ├── main.py                 # 应用入口
│   └── dependencies.py         # 全局依赖
├── tests/                      # 测试
│   ├── api/
│   ├── services/
│   └── conftest.py
├── migrations/                 # 数据库迁移
├── scripts/                    # 脚本
├── .env.example
├── requirements.txt
├── pyproject.toml
└── Dockerfile
```

### 3.3 API 路由设计

```python
# app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import auth, users, models, tasks, results, subscriptions

app = FastAPI(
    title="淘宝智能换装助手 API",
    version="1.0.0",
    description="AI虚拟试衣SaaS平台后端API"
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://example.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 路由注册
app.include_router(auth.router, prefix="/api/v1/auth", tags=["认证"])
app.include_router(users.router, prefix="/api/v1/users", tags=["用户"])
app.include_router(models.router, prefix="/api/v1/models", tags=["模特"])
app.include_router(tasks.router, prefix="/api/v1/tasks", tags=["任务"])
app.include_router(results.router, prefix="/api/v1/results", tags=["结果"])
app.include_router(subscriptions.router, prefix="/api/v1/subscriptions", tags=["订阅"])
```

### 3.4 核心数据模型设计

```python
# app/models/task.py
from sqlalchemy import Column, Integer, String, Enum, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship
from app.db.base import Base
import enum

class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    model_id = Column(Integer, ForeignKey("models.id"), nullable=False)

    # 任务配置
    clothing_image_url = Column(String, nullable=False)
    poses = Column(JSON, default=list)  # 选择的姿势列表
    settings = Column(JSON, default=dict)  # 其他设置

    # 任务状态
    status = Column(Enum(TaskStatus), default=TaskStatus.PENDING)
    progress = Column(Integer, default=0)
    error_message = Column(String, nullable=True)

    # 时间戳
    created_at = Column(DateTime, nullable=False)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    # 关系
    user = relationship("User", back_populates="tasks")
    model = relationship("Model", back_populates="tasks")
    results = relationship("TaskResult", back_populates="task", cascade="all, delete-orphan")
```

```python
# app/models/model.py
class Model(Base):
    __tablename__ = "models"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # 模特信息
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    image_url = Column(String, nullable=False)

    # 分类和标签
    category = Column(String, nullable=True)  # 季节、风格等
    tags = Column(JSON, default=list)
    is_default = Column(Boolean, default=False)

    # 图片质量检测
    quality_score = Column(Float, nullable=True)
    resolution = Column(String, nullable=True)

    # 时间戳
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)

    # 关系
    user = relationship("User", back_populates="models")
    tasks = relationship("Task", back_populates="model")
```

### 3.5 Celery 任务定义

```python
# app/workers/tasks/try_on.py
from celery import shared_task
from app.workers.inference.pipelines import VirtualTryOnPipeline
from app.services.storage_service import StorageService
from app.services.task_service import TaskService

@shared_task(bind=True, max_retries=3)
def virtual_try_on_task(
    self,
    task_id: int,
    model_image_url: str,
    clothing_image_url: str,
    poses: list[str]
):
    """
    虚拟试衣异步任务
    """
    try:
        # 更新任务状态
        TaskService.update_status(task_id, "processing")

        # 初始化推理管道
        pipeline = VirtualTryOnPipeline()

        results = []
        total_poses = len(poses)

        for i, pose in enumerate(poses):
            # 更新进度
            progress = int((i / total_poses) * 100)
            TaskService.update_progress(task_id, progress)

            # 执行推理
            result_image = pipeline.generate(
                model_image=model_image_url,
                clothing_image=clothing_image_url,
                pose=pose
            )

            # 上传结果
            result_url = StorageService.upload_result(
                image=result_image,
                task_id=task_id,
                pose=pose
            )

            results.append({
                "pose": pose,
                "url": result_url
            })

        # 保存结果
        TaskService.complete_task(task_id, results)

        return {"task_id": task_id, "results": results}

    except Exception as e:
        TaskService.fail_task(task_id, str(e))
        raise self.retry(exc=e, countdown=60)
```

---

## 4. AI 推理服务架构

### 4.1 模型架构

```
AI 推理服务
├── 模型加载层
│   ├── Stable Diffusion 1.5/2.1
│   ├── ControlNet (OpenPose, Canny, Depth)
│   └── IDM-VTON (专业换装模型)
├── 推理管道层
│   ├── 单姿势换装管道
│   ├── 多姿势批量管道
│   └── 图片后处理管道
└── 优化层
    ├── 模型量化 (FP16/BF16)
    ├── xFormers 加速
    ├── TensorRT (可选)
    └── 批处理优化
```

### 4.2 推理流程设计

```
用户上传衣服图片
       ↓
   图片预处理
   - 背景移除
   - 衣服分割
   - 质量检测
       ↓
   姿势生成
   - 提取模特姿态
   - 应用目标姿势
       ↓
   换装推理
   - ControlNet 引导
   - Stable Diffusion 生成
   - 多姿势批量处理
       ↓
   后处理
   - 边缘融合
   - 光影调整
   - 质量增强
       ↓
   结果输出
```

### 4.3 推理代码结构

```python
# app/workers/inference/pipelines.py
import torch
from diffusers import (
    StableDiffusionControlNetPipeline,
    ControlNetModel,
    UniPCMultistepScheduler
)
from app.core.config import settings

class VirtualTryOnPipeline:
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self._load_models()

    def _load_models(self):
        """加载AI模型到GPU内存"""
        # 加载 ControlNet
        self.controlnet = ControlNetModel.from_pretrained(
            "lllyasviel/control_v11p_sd15_openpose",
            torch_dtype=torch.float16
        ).to(self.device)

        # 加载主模型
        self.pipe = StableDiffusionControlNetPipeline.from_pretrained(
            "runwayml/stable-diffusion-v1-5",
            controlnet=self.controlnet,
            torch_dtype=torch.float16,
            scheduler=UniPCMultistepScheduler.from_config(
                pretrained_model_name_or_path="runwayml/stable-diffusion-v1-5",
                subfolder="scheduler"
            )
        ).to(self.device)

        # 优化设置
        self.pipe.enable_xformers_memory_efficient_attention()
        self.pipe.enable_model_cpu_offload()

    def generate(
        self,
        model_image: str,
        clothing_image: str,
        pose: str,
        **kwargs
    ) -> bytes:
        """
        执行换装推理

        Args:
            model_image: 模特图片路径/URL
            clothing_image: 衣服图片路径/URL
            pose: 姿势类型 (front, side, back, etc.)

        Returns:
            生成的图片字节数据
        """
        # 1. 预处理图片
        model_tensor = self._preprocess_model(model_image, pose)
        clothing_tensor = self._preprocess_clothing(clothing_image)

        # 2. 生成控制图
        control_image = self._generate_control_image(model_tensor, pose)

        # 3. 执行推理
        prompt = self._build_prompt(clothing_tensor)
        negative_prompt = "lowres, bad anatomy, bad hands, text, error, missing fingers, extra digit, fewer digits, cropped, worst quality, low quality, normal quality, jpeg artifacts, signature, watermark, username, blurry"

        result = self.pipe(
            prompt=prompt,
            negative_prompt=negative_prompt,
            image=control_image,
            num_inference_steps=30,
            guidance_scale=7.5,
            height=768,
            width=576
        ).images[0]

        # 4. 后处理
        result = self._postprocess(result, clothing_tensor)

        return result

    def _preprocess_model(self, image: str, pose: str) -> torch.Tensor:
        """预处理模特图片"""
        # 提取姿态、调整尺寸等
        pass

    def _preprocess_clothing(self, image: str) -> torch.Tensor:
        """预处理衣服图片"""
        # 背景移除、衣服分割等
        pass

    def _generate_control_image(self, model: torch.Tensor, pose: str) -> torch.Tensor:
        """生成控制图（骨架、边缘等）"""
        pass

    def _build_prompt(self, clothing: torch.Tensor) -> str:
        """构建提示词"""
        # 基于衣服特征构建prompt
        pass

    def _postprocess(self, image, clothing: torch.Tensor) -> bytes:
        """后处理图片"""
        # 边缘融合、光影调整等
        pass
```

### 4.4 GPU 资源管理

```python
# app/workers/inference/models.py
class ModelManager:
    """
    模型管理器 - 负责模型的加载、卸载和内存管理
    """
    _instance = None
    _models = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def get_pipeline(self, model_type: str = "default"):
        """获取推理管道（单例模式）"""
        if model_type not in self._models:
            self._models[model_type] = VirtualTryOnPipeline()
        return self._models[model_type]

    def unload_model(self, model_type: str):
        """卸载模型释放内存"""
        if model_type in self._models:
            del self._models[model_type]
            torch.cuda.empty_cache()

    def get_gpu_memory_info(self):
        """获取GPU内存信息"""
        return {
            "allocated": torch.cuda.memory_allocated() / 1024**3,  # GB
            "reserved": torch.cuda.memory_reserved() / 1024**3,     # GB
            "free": (torch.cuda.get_device_properties(0).total_memory -
                    torch.cuda.memory_reserved()) / 1024**3        # GB
        }
```

---

## 5. 数据库设计

### 5.1 ER 图

```
┌─────────────┐       ┌─────────────┐       ┌─────────────┐
│    users    │       │   models    │       │   tasks     │
├─────────────┤       ├─────────────┤       ├─────────────┤
│ id (PK)     │───┐   │ id (PK)     │───┐   │ id (PK)     │
│ email       │   │   │ user_id (FK)│───┘   │ user_id (FK)│───┐
│ password    │   │   │ name        │       │ model_id(FK)│───┘
│ name        │   │   │ image_url   │       │ status      │
│ avatar_url  │   │   │ is_default  │       │ progress    │
│ created_at  │   │   │ created_at  │       │ clothing_url│
└─────────────┤   └─────────────┤       │ poses (JSON)│
       │             │        │       │ created_at  │
       │             │        │       └─────────────┘
       │             │        │              │
       ▼             ▼        ▼              ▼
┌─────────────┐ ┌─────────────┐       ┌─────────────┐
│subscriptions│ │ task_results│       │   quotas    │
├─────────────┤ ├─────────────┤       ├─────────────┤
│ id (PK)     │ │ id (PK)     │       │ id (PK)     │
│ user_id (FK)│ │ task_id (FK)│       │ user_id (FK)│
│ plan_type   │ │ pose        │       │ plan_type   │
│ status      │ │ image_url   │       │ used_count  │
│ expires_at  │ │ created_at  │       │ limit       │
│ created_at  │ └─────────────┘       │ reset_at    │
└─────────────┘                       └─────────────┘
```

### 5.2 核心表结构

```sql
-- 用户表
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    name VARCHAR(100),
    avatar_url VARCHAR(500),
    plan_type VARCHAR(50) DEFAULT 'free',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 模特模板表
CREATE TABLE models (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    image_url VARCHAR(500) NOT NULL,
    category VARCHAR(50),
    tags JSONB DEFAULT '[]',
    is_default BOOLEAN DEFAULT FALSE,
    quality_score DECIMAL(3,2),
    resolution VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 任务表
CREATE TABLE tasks (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    model_id INTEGER REFERENCES models(id) ON DELETE CASCADE,
    clothing_image_url VARCHAR(500) NOT NULL,
    poses JSONB DEFAULT '[]',
    settings JSONB DEFAULT '{}',
    status VARCHAR(20) DEFAULT 'pending',
    progress INTEGER DEFAULT 0,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP,
    completed_at TIMESTAMP
);

-- 任务结果表
CREATE TABLE task_results (
    id SERIAL PRIMARY KEY,
    task_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE,
    pose VARCHAR(50) NOT NULL,
    image_url VARCHAR(500) NOT NULL,
    thumbnail_url VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 配额表
CREATE TABLE quotas (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    plan_type VARCHAR(50) NOT NULL,
    used_count INTEGER DEFAULT 0,
    limit INTEGER NOT NULL,
    reset_at TIMESTAMP NOT NULL
);
```

---

## 6. 部署架构

### 6.1 容器化部署

```yaml
# docker-compose.yml
version: '3.8'

services:
  # Nginx 反向代理
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf
      - ./nginx/ssl:/etc/nginx/ssl
    depends_on:
      - api
    networks:
      - app-network

  # FastAPI 应用
  api:
    build:
      context: ./backend
      dockerfile: Dockerfile
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/app
      - REDIS_URL=redis://redis:6379
    depends_on:
      - db
      - redis
    networks:
      - app-network

  # Celery Worker (GPU)
  celery-worker-gpu:
    build:
      context: ./backend
      dockerfile: Dockerfile.gpu
    environment:
      - CELERY_BROKER_URL=redis://redis:6379
      - CELERY_RESULT_BACKEND=redis://redis:6379
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    depends_on:
      - redis
    networks:
      - app-network

  # Celery Worker (CPU)
  celery-worker-cpu:
    build:
      context: ./backend
      dockerfile: Dockerfile
    command: celery -A app.workers.celery_app worker --loglevel=info -Q image-process
    environment:
      - CELERY_BROKER_URL=redis://redis:6379
    depends_on:
      - redis
    networks:
      - app-network

  # PostgreSQL 数据库
  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=app
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
    volumes:
      - postgres-data:/var/lib/postgresql/data
    networks:
      - app-network

  # Redis 缓存/消息队列
  redis:
    image: redis:7-alpine
    networks:
      - app-network

  # 前端应用
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    networks:
      - app-network

networks:
  app-network:
    driver: bridge

volumes:
  postgres-data:
```

### 6.2 生产环境架构

```
                    ┌─────────────────┐
                    │   CloudFlare    │
                    │   (CDN + WAF)   │
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │   Load Balancer │
                    │   (ALB/SLB)     │
                    └────────┬────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
┌───────▼───────┐  ┌────────▼────────┐  ┌────────▼────────┐
│   Web Server  │  │   Web Server    │  │   Web Server    │
│   (Nginx)     │  │   (Nginx)       │  │   (Nginx)       │
└───────┬───────┘  └────────┬────────┘  └────────┬────────┘
        │                    │                    │
        └────────────────────┼────────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
┌───────▼───────┐  ┌────────▼────────┐  ┌────────▼────────┐
│  FastAPI App  │  │  FastAPI App    │  │  FastAPI App    │
│  Instance 1   │  │  Instance 2     │  │  Instance 3     │
└───────────────┘  └─────────────────┘  └─────────────────┘
        │                    │                    │
        └────────────────────┼────────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
┌───────▼───────┐  ┌────────▼────────┐  ┌────────▼────────┐
│ PostgreSQL    │  │  Redis Cluster  │  │  RabbitMQ       │
│ (Primary)     │  │                 │  │                 │
└───────┬───────┘  └─────────────────┘  └─────────────────┘
        │
┌───────▼───────┐
│ PostgreSQL    │
│ (Replica)     │
└───────────────┘

        ┌────────────────────────────────┐
        │   GPU Inference Cluster        │
        ├────────────────────────────────┤
        │  ┌──────────────────────────┐  │
        │  │  GPU Worker 1 (A100)     │  │
        │  └──────────────────────────┘  │
        │  ┌──────────────────────────┐  │
        │  │  GPU Worker 2 (A100)     │  │
        │  └──────────────────────────┘  │
        │  ┌──────────────────────────┐  │
        │  │  GPU Worker 3 (V100)     │  │
        │  └──────────────────────────┘  │
        └────────────────────────────────┘
```

### 6.3 CI/CD 流程

```yaml
# .github/workflows/deploy.yml
name: Deploy to Production

on:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Run tests
        run: |
          cd backend && pytest
          cd frontend && npm test

  build:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - name: Build Docker images
        run: |
          docker build -t registry/app-api:${{ github.sha }} ./backend
          docker build -t registry/app-frontend:${{ github.sha }} ./frontend

      - name: Push to registry
        run: |
          docker push registry/app-api:${{ github.sha }}
          docker push registry/app-frontend:${{ github.sha }}

  deploy:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - name: Deploy to production
        run: |
          kubectl set image deployment/api api=registry/app-api:${{ github.sha }}
          kubectl set image deployment/frontend frontend=registry/app-frontend:${{ github.sha }}
```

---

## 7. 安全设计

### 7.1 认证与授权

```python
# app/core/security.py
from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def create_access_token(data: dict, expires_delta: timedelta = None):
    """创建JWT访问令牌"""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(hours=24))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")

def verify_token(token: str):
    """验证JWT令牌"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        return payload
    except JWTError:
        return None
```

### 7.2 速率限制

```python
# app/middleware/rate_limit.py
from fastapi import Request, HTTPException
from redis import Redis

redis = Redis.from_url(settings.REDIS_URL)

async def rate_limit(request: Request, user_id: int):
    """基于用户的API速率限制"""
    key = f"rate_limit:{user_id}"
    count = redis.incr(key)

    if count == 1:
        redis.expire(key, 60)  # 60秒窗口

    if count > 100:  # 每分钟100次请求
        raise HTTPException(status_code=429, detail="Too many requests")
```

### 7.3 数据加密

- 传输层：全站 HTTPS (TLS 1.3)
- 存储层：敏感字段 AES-256 加密
- 密码：bcrypt 哈希 (cost=12)

---

## 8. 监控与运维

### 8.1 监控指标

```python
# app/main.py
from prometheus_client import Counter, Histogram, make_asgi_app

# 定义指标
request_count = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

request_duration = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration',
    ['method', 'endpoint']
)

task_duration = Histogram(
    'task_processing_duration_seconds',
    'Task processing duration',
    ['task_type']
)

# 挂载 /metrics 端点
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)
```

### 8.2 日志管理

```python
# app/core/logging.py
from loguru import logger
import sys

logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO"
)
logger.add(
    "logs/app.log",
    rotation="500 MB",
    retention="30 days",
    compression="zip"
)
```

---

## 9. 性能优化

### 9.1 前端优化

| 优化项 | 实现方案 |
|--------|---------|
| 代码分割 | React.lazy + Suspense |
| 图片优化 | WebP 格式 + 响应式图片 |
| 缓存策略 | Service Worker + Cache API |
| CDN 加速 | 静态资源 CDN 分发 |
| 懒加载 | Intersection Observer |

### 9.2 后端优化

| 优化项 | 实现方案 |
|--------|---------|
| 数据库连接池 | SQLAlchemy async pool |
| Redis 缓存 | 热点数据缓存 |
| 异步处理 | Celery + Redis |
| GPU 优化 | xFormers + FP16 |
| 批处理 | 多姿势批量推理 |

---

## 10. 扩展性设计

### 10.1 水平扩展

- **API 服务**: 无状态设计，可任意扩展实例
- **Worker 服务**: 基于队列，可根据负载动态扩缩容
- **数据库**: 读写分离 + 分库分表准备

### 10.2 微服务演进

```
当前架构（单体）
        ↓
功能拆分（按业务域）
        ↓
独立部署
        ↓
微服务架构
```

---

**文档版本**: v1.0
**最后更新**: 2024-01-19
**维护者**: 系统架构团队
