"""Web爬虫服务 - 使用Chrome远程调试自动化图像生成"""

import asyncio
import os
import tempfile
from pathlib import Path
from typing import Optional

import httpx
from pyppeteer import connect
from pyppeteer.errors import TimeoutError as PyppeteerTimeoutError

from app.core.logging import logger


class ScrapingError(Exception):
    """爬虫操作错误"""
    pass


class WebScraperService:
    """Web爬虫服务 - 用于自动化网页图像生成"""

    # 目标页面URL
    TARGET_URL = "https://www.volcengine.com/experience/ark?mode=vision&modelId=doubao-seedream-4-5-251128&tab=GenImage"

    # Chrome远程调试地址
    CHROME_DEBUG_URL = "http://localhost:9222"

    # 超时设置（毫秒）
    PAGE_LOAD_TIMEOUT = 30000  # 页面加载超时30秒
    IMAGE_GENERATION_TIMEOUT = 120000  # 图像生成超时120秒（2分钟）
    WAIT_ELEMENT_TIMEOUT = 10000  # 等待元素超时10秒

    # 选择器
    SELECTORS = {
        "image_history_cards": '[data-testid="image-history-list-image-card"] img',
        "uploader": '[data-testid="image-sender-uploader"]',
        "file_input": 'input[type="file"]',
        "prompt_input": ".cm-line",
        "submit_button": '[data-testid="image-sender-submit-button"]',
    }

    def __init__(
        self,
        chrome_debug_url: str = CHROME_DEBUG_URL,
        timeout: int = IMAGE_GENERATION_TIMEOUT,
    ):
        """初始化爬虫服务

        Args:
            chrome_debug_url: Chrome远程调试地址
            timeout: 图像生成超时时间（毫秒）
        """
        self.chrome_debug_url = chrome_debug_url
        self.timeout = timeout
        self.browser = None
        self.page = None
        self._client = None

    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()

    async def connect(self) -> None:
        """连接到Chrome远程调试实例"""
        try:
            logger.info(f"连接到Chrome远程调试: {self.chrome_debug_url}")
            self.browser = await connect(
                browserURL=self.chrome_debug_url,
                defaultViewport=None,
            )
            # 获取现有页面或创建新页面
            pages = await self.browser.pages()
            if pages:
                self.page = pages[0]
            else:
                self.page = await self.browser.newPage()

            logger.info("成功连接到Chrome浏览器")
        except Exception as e:
            logger.error(f"连接Chrome失败: {e}")
            raise ScrapingError(f"无法连接到Chrome远程调试: {e}") from e

    async def close(self) -> None:
        """关闭连接"""
        if self.browser:
            try:
                await self.browser.disconnect()
                logger.info("已断开Chrome连接")
            except Exception as e:
                logger.warning(f"断开连接时出错: {e}")

    async def generate_image(
        self,
        image_url: str,
        prompt: str,
    ) -> str:
        """生成换装图片

        Args:
            image_url: 待换装的图片URL
            prompt: 提示词内容

        Returns:
            生成的图片URL

        Raises:
            ScrapingError: 爬虫操作失败
        """
        if not self.page:
            raise ScrapingError("未连接到浏览器，请先调用connect()")

        temp_file = None
        try:
            # 1. 下载图片到临时目录
            temp_file = await self._download_image(image_url)
            logger.info(f"图片已下载到临时文件: {temp_file}")

            # 2. 导航到目标页面
            await self._navigate_to_page()

            # 3. 记录当前图片数量
            initial_count = await self._get_image_count()
            logger.info(f"当前历史图片数量: {initial_count}")

            # 4. 上传图片
            await self._upload_image(temp_file)
            logger.info("图片上传成功")

            # 5. 输入提示词
            await self._input_prompt(prompt)
            logger.info(f"提示词已输入: {prompt[:50]}...")

            # 6. 点击生成按钮
            await self._click_generate()
            logger.info("已点击生成按钮，等待图像生成...")

            # 7. 等待新图片生成（带超时）
            new_image_url = await self._wait_for_new_image(initial_count)
            logger.info(f"成功生成图片: {new_image_url}")

            return new_image_url

        except PyppeteerTimeoutError as e:
            logger.error(f"操作超时: {e}")
            raise ScrapingError(f"图像生成超时（超过{self.timeout/1000}秒）") from e
        except Exception as e:
            logger.error(f"生成图片失败: {e}")
            raise ScrapingError(f"生成图片失败: {e}") from e
        finally:
            # 清理临时文件
            if temp_file and os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                    logger.info(f"已清理临时文件: {temp_file}")
                except Exception as e:
                    logger.warning(f"清理临时文件失败: {e}")

    async def _download_image(self, url: str) -> str:
        """下载图片到临时文件

        Args:
            url: 图片URL

        Returns:
            临时文件路径
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url)
            response.raise_for_status()

            # 创建临时文件
            suffix = Path(url).suffix or ".jpg"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as f:
                f.write(response.content)
                return f.name

    async def _navigate_to_page(self) -> None:
        """导航到目标页面"""
        logger.info(f"导航到页面: {self.TARGET_URL}")
        try:
            await self.page.goto(
                self.TARGET_URL,
                waitUntil="networkidle0",
                timeout=self.PAGE_LOAD_TIMEOUT,
            )
            # 等待页面加载完成
            await asyncio.sleep(2)
        except PyppeteerTimeoutError:
            logger.warning("页面加载超时，继续操作")

    async def _get_image_count(self) -> int:
        """获取当前历史图片数量"""
        try:
            await self.page.waitForSelector(
                self.SELECTORS["image_history_cards"],
                timeout=self.WAIT_ELEMENT_TIMEOUT,
            )
            images = await self.page.querySelectorAll(
                self.SELECTORS["image_history_cards"]
            )
            return len(images)
        except PyppeteerTimeoutError:
            # 如果没有找到历史图片，返回0
            return 0

    async def _upload_image(self, file_path: str) -> None:
        """上传图片到页面

        Args:
            file_path: 本地图片文件路径
        """
        # 点击上传区域
        await self.page.waitForSelector(
            self.SELECTORS["uploader"],
            timeout=self.WAIT_ELEMENT_TIMEOUT,
        )
        await self.page.click(self.SELECTORS["uploader"])
        await asyncio.sleep(0.5)

        # 通过file input上传文件
        await self.page.waitForSelector(
            self.SELECTORS["file_input"],
            timeout=self.WAIT_ELEMENT_TIMEOUT,
        )
        await self.page.querySelector(self.SELECTORS["file_input"])

        # 将文件路径转换为绝对路径
        abs_path = os.path.abspath(file_path)
        await self.page.uploadFile(self.SELECTORS["file_input"], abs_path)

        # 等待上传完成
        await asyncio.sleep(2)

    async def _input_prompt(self, prompt: str) -> None:
        """输入提示词

        Args:
            prompt: 提示词内容
        """
        await self.page.waitForSelector(
            self.SELECTORS["prompt_input"],
            timeout=self.WAIT_ELEMENT_TIMEOUT,
        )

        # 清空现有内容并输入新提示词
        await self.page.click(self.SELECTORS["prompt_input"])
        await self.page.evaluate(
            """selector => {
                const element = document.querySelector(selector);
                if (element) element.textContent = '';
            }""",
            self.SELECTORS["prompt_input"],
        )
        await self.page.type(self.SELECTORS["prompt_input"], prompt)
        await asyncio.sleep(0.5)

    async def _click_generate(self) -> None:
        """点击生成按钮"""
        await self.page.waitForSelector(
            self.SELECTORS["submit_button"],
            timeout=self.WAIT_ELEMENT_TIMEOUT,
        )

        # 等待按钮可点击
        await self.page.waitForFunction(
            """selector => {
                const btn = document.querySelector(selector);
                return btn && !btn.disabled;
            }""",
            self.SELECTORS["submit_button"],
            options={"timeout": self.WAIT_ELEMENT_TIMEOUT},
        )

        await self.page.click(self.SELECTORS["submit_button"])

    async def _wait_for_new_image(self, initial_count: int) -> str:
        """等待新图片生成

        Args:
            initial_count: 初始图片数量

        Returns:
            新生成的图片URL

        Raises:
            ScrapingError: 等待超时
        """
        start_time = asyncio.get_event_loop().time()
        check_interval = 2  # 每2秒检查一次

        while True:
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed * 1000 > self.timeout:
                raise ScrapingError(
                    f"等待图像生成超时（超过{self.timeout/1000}秒）"
                )

            try:
                # 获取当前所有图片
                await self.page.waitForSelector(
                    self.SELECTORS["image_history_cards"],
                    timeout=5000,
                )
                images = await self.page.querySelectorAll(
                    self.SELECTORS["image_history_cards"]
                )

                current_count = len(images)
                logger.info(f"检查图片数量: {current_count} (初始: {initial_count})")

                # 如果有新图片
                if current_count > initial_count:
                    # 获取最新的图片
                    new_image = images[-1]
                    src = await self.page.evaluate(
                        "element => element.getAttribute('src')", new_image
                    )

                    if src:
                        logger.info(f"检测到新图片: {src}")
                        return src

                # 等待一段时间再检查
                await asyncio.sleep(check_interval)

            except PyppeteerTimeoutError:
                # 继续等待
                await asyncio.sleep(check_interval)
            except Exception as e:
                logger.warning(f"检查新图片时出错: {e}")
                await asyncio.sleep(check_interval)


# 全局服务实例
_scraper_service: Optional[WebScraperService] = None


def get_web_scraper_service() -> WebScraperService:
    """获取爬虫服务实例

    Returns:
        WebScraperService实例
    """
    global _scraper_service
    if _scraper_service is None:
        _scraper_service = WebScraperService()
    return _scraper_service
