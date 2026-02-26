.PHONY: all dev dev-backend dev-frontend build up down restart clean logs

# 默认目标
all: dev

# 开发模式
dev:
	@echo "启动开发环境..."
	docker-compose up

dev-backend:
	@echo "启动后端开发环境..."
	docker-compose up postgres redis api

dev-frontend:
	@echo "启动前端开发环境..."
	docker-compose up frontend

# 构建镜像
build:
	@echo "构建Docker镜像..."
	docker-compose build

# 启动服务
up:
	@echo "启动服务..."
	docker-compose up -d

# 停止服务
down:
	@echo "停止服务..."
	docker-compose down

# 重启服务
restart: down up

# 清理
clean:
	@echo "清理容器和卷..."
	docker-compose down -v
	rm -rf fe/node_modules
	rm -rf be/.venv

# 查看日志
logs:
	docker-compose logs -f

# 后端日志
logs-backend:
	docker-compose logs -f api celery-worker-gpu celery-worker-cpu

# 前端日志
logs-frontend:
	docker-compose logs -f frontend

# 数据库操作
db-migrate:
	@echo "运行数据库迁移..."
	docker-compose exec api alembic upgrade head

db-reset:
	@echo "重置数据库..."
	docker-compose exec postgres psql -U postgres -c DROP DATABASE taobao_virtual_studio;
	docker-compose exec postgres psql -U postgres -c CREATE DATABASE taobao_virtual_studio;
	docker-compose exec api alembic upgrade head

# 安装依赖
install-backend:
	@echo "安装后端依赖..."
	cd be && pip install -r requirements.txt

install-frontend:
	@echo "安装前端依赖..."
	cd fe && npm install

install: install-backend install-frontend
