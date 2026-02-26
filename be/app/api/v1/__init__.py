"""API v1 路由模块"""

from fastapi import APIRouter

from app.api.v1.endpoints import auth, models, payment, tasks, users, uploads

api_router = APIRouter(prefix="/api/v1")

# 注册各模块路由
api_router.include_router(auth.router, prefix="/auth", tags=["认证"])
api_router.include_router(users.router, prefix="/users", tags=["用户"])
api_router.include_router(models.router, prefix="/models", tags=["模特"])
api_router.include_router(uploads.router, prefix="/uploads", tags=["上传"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["任务"])
api_router.include_router(payment.router, prefix="/payment", tags=["支付"])
