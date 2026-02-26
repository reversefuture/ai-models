# 淘宝智能换装助手

面向淘宝服装店主的B端SaaS应用，提供AI虚拟试衣服务。

## 技术栈

### 后端
- FastAPI + Python 3.11+
- SQLAlchemy 2.0 (ORM)
- PostgreSQL 15+ (数据库)
- Redis 7+ (缓存/消息队列)
- Celery (异步任务处理)
- PyTorch + Stable Diffusion (AI推理)

### 前端
- React 18 + TypeScript
- Zustand (状态管理)
- TanStack Query (数据获取)
- React Router v6 (路由)
- Tailwind CSS (样式)
- Vite (构建工具)

## 快速开始

### 使用 Docker Compose (推荐)

```bash
# 1. 克隆项目
git clone <repository-url>
cd ai-models

# 2. 启动服务
docker-compose up -d

# 3. 查看日志
docker-compose logs -f
```

服务启动后：
- 前端: http://localhost:3000
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs

### 本地开发

#### 后端开发

```bash
cd be

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env

# 运行数据库迁移

# 启动开发服务器
# uvicorn app.main:app --reload
python -m app.main
```

#### 前端开发

```bash
cd fe

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

## 项目结构

```
.
├── be/                      # 后端项目
│   ├── app/
│   │   ├── api/             # API路由
│   │   ├── core/            # 核心配置
│   │   ├── db/              # 数据库配置
│   │   ├── models/          # 数据库模型
│   │   ├── schemas/         # Pydantic模型
│   │   ├── services/        # 业务逻辑
│   │   └── main.py          # 应用入口
│   ├── workers/             # Celery任务
│   └── requirements.txt
│
├── fe/                      # 前端项目
│   ├── src/
│   │   ├── api/             # API客户端
│   │   ├── components/      # React组件
│   │   ├── pages/           # 页面组件
│   │   ├── stores/          # Zustand状态管理
│   │   ├── types/           # TypeScript类型
│   │   └── main.tsx         # 应用入口
│   ├── package.json
│   └── vite.config.ts
│
└── docker-compose.yml       # Docker编排配置
```

## 环境变量

### 后端 (.env)

```env
# 数据库配置
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/taobao_virtual_studio
REDIS_URL=redis://localhost:6379/0

# JWT认证配置
SECRET_KEY=your-secret-key

# Cloudflare R2 配置
R2_ACCOUNT_ID=your-r2-account-id
R2_ACCESS_KEY_ID=your-r2-access-key-id
R2_SECRET_ACCESS_KEY=your-r2-secret-access-key
R2_BUCKET_NAME=taobao-virtual-studio
R2_ENDPOINT_URL=https://<account_id>.r2.cloudflarestorage.com
R2_PUBLIC_URL=https://your-custom-domain.com
```

#### Cloudflare R2 配置说明

1. **创建 R2 Bucket**
   - 登录 Cloudflare Dashboard
   - 进入 R2 Object Storage
   - 创建一个新的 Bucket（如：`taobao-virtual-studio`）

2. **获取 API Token**
   - 在 R2 页面，点击 "Manage R2 API Tokens"
   - 创建新的 API Token，选择 "Edit" 权限
   - 记录生成的 `Access Key ID` 和 `Secret Access Key`

3. **配置自定义域名（可选但推荐）**
   - 在 R2 Bucket 设置中，点击 "Public Access"
   - 添加自定义域名（如：`cdn.yourdomain.com`）
   - 配置 DNS 记录指向 Cloudflare
   - 将 `R2_PUBLIC_URL` 设置为你的自定义域名

4. **获取 Endpoint URL**
   - R2 的 S3 兼容端点格式：`https://<account_id>.r2.cloudflarestorage.com`
   - 你的 Account ID 可在 Cloudflare Dashboard 右侧找到

### 前端 (.env.local)

```env
VITE_API_BASE_URL=http://localhost:8000
```

## API文档

启动后端服务后访问 http://localhost:8000/docs 查看完整的API文档。

## 开发指南

### 数据库迁移

```bash
cd be

# 初始化 Alembic (首次使用)
python -m alembic init migrations

# 创建新迁移
python -m alembic revision --autogenerate -m "描述"

# 执行迁移
python -m alembic upgrade head

# 回滚迁移
python -m alembic downgrade -1

# 查看当前版本
python -m alembic current

# 查看迁移历史
python -m alembic history

# 重置数据库到指定版本 (慎用)
python -m alembic stamp head
```

### 代码规范

```bash
# 后端代码检查
cd be
ruff check .
black .

# 前端代码检查
cd fe
npm run lint
npm run format
```

## 功能特性

- ✅ 用户认证与授权
- ✅ 模特模板管理
- ✅ AI换装任务创建
- ✅ 多姿势批量生成
- ✅ 任务进度实时追踪
- ✅ 结果预览与下载
- ✅ 配额管理
- ✅ 订阅计划

## 待办事项

- [ ] 集成真实AI推理模型
- [ ] 完善Celery异步任务
- [ ] 添加WebSocket实时通知
- [ ] 实现支付集成
- [ ] 添加图片微调功能
- [ ] 完善单元测试覆盖

## 许可证

Copyright © 2024
