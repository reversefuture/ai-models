"""AI模型提供商枚举"""

import enum


class ModelProvider(str, enum.Enum):
    """AI模型提供商"""

    MOCK = "mock"  # 模拟模式
    ZHIPUAI = "zhipuai"  # 智谱AI
    ARK = "ark"  # 火山引擎 Ark (Doubao)
    WEB_SCRAPER = "web_scraper"  # Web爬虫模式（Chrome自动化）

    @classmethod
    def values(cls) -> list[str]:
        """获取所有提供商值"""
        return [member.value for member in cls]

    @classmethod
    def get_display_name(cls, value: str) -> str:
        """获取提供商显示名称"""
        display_names = {
            "mock": "模拟模式",
            "zhipuai": "智谱AI (GLM)",
            "ark": "火山引擎 (豆包)",
            "web_scraper": "Web爬虫 (Chrome自动化)",
        }
        return display_names.get(value, value)
