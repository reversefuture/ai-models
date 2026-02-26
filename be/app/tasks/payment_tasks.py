"""支付相关后台任务"""

import asyncio
from loguru import logger

from app.db.session import async_session_maker
from app.services.payment_service import PaymentService


async def cleanup_expired_orders() -> int:
    """清理过期的支付订单

    Returns:
        清理的订单数量
    """
    async with async_session_maker() as db:
        payment_service = PaymentService(db)
        count = await payment_service.cleanup_expired_orders()
        return count


async def schedule_cleanup_task():
    """定时清理任务调度器

    每30分钟执行一次清理
    """
    import asyncio

    from app.core.config import settings

    interval = settings.ORDER_CLEANUP_INTERVAL_MINUTES * 60

    logger.info(f"启动订单清理任务，间隔: {settings.ORDER_CLEANUP_INTERVAL_MINUTES} 分钟")

    while True:
        try:
            count = await cleanup_expired_orders()
            if count > 0:
                logger.info(f"定时清理完成，清理了 {count} 个过期订单")
        except Exception as e:
            logger.error(f"订单清理任务执行失败: {e}")

        await asyncio.sleep(interval)


def start_cleanup_task():
    """启动清理任务（在应用启动时调用）

    用法：
    在 app/main.py 的 lifespan 函数中添加：

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
        # 启动清理任务
        asyncio.create_task(start_cleanup_task())
        yield
    """
    return asyncio.create_task(schedule_cleanup_task())
