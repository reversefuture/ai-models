"""ZhipuAI 图片生成服务"""

import asyncio
from typing import List

from zai import ZhipuAiClient

from app.core.config import settings
from app.core.logging import logger


class ZhipuImageError(Exception):
    """ZhipuAI 图片生成错误"""
    pass


class ZhipuImageService:
    """ZhipuAI 图片生成服务"""

    def __init__(self, api_key: str | None = None):
        """初始化 ZhipuAI 服务

        Args:
            api_key: ZhipuAI API Key，如果不提供则从配置中读取
        """
        self.api_key = api_key or settings.ZHIPUAI_API_KEY
        if not self.api_key:
            raise ValueError("ZHIPUAI_API_KEY 未配置")

        self.client = ZhipuAiClient(api_key=self.api_key)

    async def generate_image(
        self,
        prompt: str,
        size: str = "1280x1280",
    ) -> str:
        """生成单张图片

        Args:
            prompt: 图片生成提示词
            size: 图片尺寸，默认 1280x1280

        Returns:
            生成的图片 URL

        Raises:
            ZhipuImageError: 图片生成失败
        """
        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.client.images.generations(
                    model="glm-image",
                    prompt=prompt,
                    size=size,
                ),
            )

            if not response.data or len(response.data) == 0:
                raise ZhipuImageError("未返回生成的图片")

            image_url = response.data[0].url
            logger.info(f"成功生成图片: {image_url}")
            return image_url

        except Exception as e:
            logger.error(f"图片生成失败: {e}")
            raise ZhipuImageError(f"图片生成失败: {e}") from e

    async def generate_images(
        self,
        prompts: List[str],
        size: str = "1280x1280",
    ) -> List[str]:
        """批量生成图片

        Args:
            prompts: 图片生成提示词列表
            size: 图片尺寸，默认 1280x1280

        Returns:
            生成的图片 URL 列表
        """
        tasks = [self.generate_image(prompt, size) for prompt in prompts]
        return await asyncio.gather(*tasks)


def generate_prompt(
    model_image_url: str,
    cloth_image_url: str,
    pose: str,
) -> str:
    """生成换装提示词

    Args:
        model_image_url: 模特图片URL
        cloth_image_url: 服装图片URL
        pose: 姿势描述

    Returns:
        生成的提示词
    """
    return f"""以 {model_image_url} 中的真人模特为基础，保持模特的真实面部特征、肤色、身材比例与自然体态，
参考 {pose} 姿势，将 {cloth_image_url} 中的服装真实、自然地穿在模特身上。

服装需完整还原原商品的：
- 版型剪裁
- 面料质感（如棉、丝、羊毛、针织、皮革等）
- 颜色与图案
- 细节（纽扣、拉链、走线、褶皱、LOGO）

换装效果需符合真实物理规律：
- 衣服与身体自然贴合
- 肩线、腰线、袖口比例准确
- 无明显拉伸、扭曲或AI伪影
- 不改变模特原有姿态与肢体结构

整体画面风格为 淘宝商业摄影风，
背景为 浅灰色摄影棚背景，
光线为 柔和棚拍光，
相机视角为 85mm 正面全身身，
整体质感达到 高端电商 级别淘宝电商模特图标准。

画面清晰、真实、干净，
无多余道具、无文字、无水印，
无多余人物，
重点突出服装上身效果，适合淘宝商品主图或详情页展示。"""


def get_zhipu_service() -> ZhipuImageService:
    """获取 ZhipuAI 服务实例

    Returns:
        ZhipuImageService 实例
    """
    return ZhipuImageService()
