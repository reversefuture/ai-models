"""Ark (Doubao) 图片生成服务"""

import asyncio
from typing import List, Optional

from openai import OpenAI

from app.core.config import settings
from app.core.logging import logger


class ArkImageError(Exception):
    """Ark 图片生成错误"""
    pass


class ArkImageService:
    """Ark (Doubao) 图片生成服务"""

    def __init__(self, api_key: str | None = None):
        """初始化 Ark 服务

        Args:
            api_key: Ark API Key，如果不提供则从配置中读取
        """
        self.api_key = api_key or settings.ARK_API_KEY
        if not self.api_key:
            raise ValueError("ARK_API_KEY 未配置")

        self.client = OpenAI(
            base_url="https://ark.cn-beijing.volces.com/api/v3",
            api_key=self.api_key,
        )

    async def generate_image(
        self,
        prompt: str,
        size: str = "2K",
        image_urls: Optional[List[str]] = None,
        ratio: str = "1:1",
        image_count: int = 1,
    ) -> str:
        """生成单张图片（支持图生图）

        Args:
            prompt: 图片生成提示词
            size: 图片尺寸，默认 2K（可选: "2K", "4K", "1080p"）
            image_urls: 参考图片URL列表（图生图时使用）
            ratio: 图片比例，默认 "1:1"（可选: "1:1", "16:9", "9:16", "4:3", "3:4"）
            image_count: 生成图片数量，默认 1（最多 15）

        Returns:
            生成的图片 URL

        Raises:
            ArkImageError: 图片生成失败

        图生图使用示例:
            ```python
            # 传入参考图片URL
            image_urls = [
                "https://example.com/model.jpg",
                "https://example.com/cloth.jpg"
            ]
            result = await generate_image(
                prompt="以1图中的模特为基础，参考2图中的服装...",
                image_urls=image_urls
            )
            ```
        """
        try:
            # 构建请求参数
            extra_params = {
                "watermark": True,
                "Ratio": ratio,
                "ImageCount": image_count,
                "Seed": -1,  # 随机种子
            }

            # 如果提供了参考图片，添加 Images 参数
            if image_urls:
                images = []
                for idx, url in enumerate(image_urls):
                    images.append({
                        "Url": url,
                    })
                extra_params["Images"] = images

            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.client.images.generate(
                    model="doubao-seedream-4-5-251128",
                    prompt=prompt,
                    size=size,
                    response_format="url",
                    extra_body=extra_params,
                ),
            )

            if not response.data or len(response.data) == 0:
                raise ArkImageError("未返回生成的图片")

            image_url = response.data[0].url
            logger.info(f"成功生成图片: {image_url}")
            return image_url # type: ignore

        except Exception as e:
            logger.error(f"图片生成失败: {e}")
            raise ArkImageError(f"图片生成失败: {e}") from e

    async def generate_images(
        self,
        prompts: List[str],
        size: str = "2K",
        image_urls_list: Optional[List[List[str]]] = None,
        ratio: str = "1:1",
    ) -> List[str]:
        """批量生成图片

        Args:
            prompts: 图片生成提示词列表
            size: 图片尺寸，默认 2K
            image_urls_list: 每个提示词对应的参考图片URL列表
            ratio: 图片比例，默认 "1:1"

        Returns:
            生成的图片 URL 列表
        """
        tasks = []
        for idx, prompt in enumerate(prompts):
            urls = None
            if image_urls_list and idx < len(image_urls_list):
                urls = image_urls_list[idx]
            tasks.append(self.generate_image(prompt, size, urls, ratio))
        return await asyncio.gather(*tasks)

    async def generate_tryon_image(
        self,
        model_image_url: str,
        cloth_image_url: str,
        pose: str = "front",
        size: str = "2K",
    ) -> str:
        """生成换装图片（图生图专用）

        Args:
            model_image_url: 模特图片URL
            cloth_image_url: 服装图片URL
            pose: 姿势描述（front, side, back等）
            size: 图片尺寸

        Returns:
            生成的换装图片URL

        Raises:
            ArkImageError: 图片生成失败
        """
        # 构建换装提示词
        prompt = self._build_tryon_prompt(model_image_url, cloth_image_url, pose)

        # 传入参考图片
        image_urls = [model_image_url, cloth_image_url]

        return await self.generate_image(
            prompt=prompt,
            size=size,
            image_urls=image_urls,
            ratio="1:1",
            image_count=1,
        )

    def _build_tryon_prompt(
        self,
        model_image_url: str,
        cloth_image_url: str,
        pose: str,
    ) -> str:
        """构建换装提示词

        Args:
            model_image_url: 模特图片URL
            cloth_image_url: 服装图片URL
            pose: 姿势描述

        Returns:
            换装提示词
        """
        pose_map = {
            "front": "正面",
            "side": "侧面",
            "back": "背面",
            "three_quarter": "四分之三侧面",
        }

        pose_desc = pose_map.get(pose, "正面")

        prompt = f"""以 1图 中的真人模特为基础，保持模特的真实面部特征、肤色、身材比例与自然体态，
参考 {pose_desc} 姿势，将 2图 中的服装真实、自然地穿在模特身上。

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
相机视角为 85mm 正面全身，
整体质感达到 高端电商 级别淘宝电商模特图标准。

画面清晰、真实、干净，
无多余道具、无文字、无水印，
无多余人物，
重点突出服装上身效果，
适合淘宝商品主图或详情页展示。"""

        return prompt


def get_ark_service() -> ArkImageService:
    """获取 Ark 服务实例

    Returns:
        ArkImageService 实例
    """
    return ArkImageService()
