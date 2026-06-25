"""网络搜索工具"""

from typing import Any, Dict, List, Optional

import httpx
from pydantic import BaseModel

from app.config import settings
from app.tools.base import BaseTool, ToolParameter, ToolResult


class SearchResult(BaseModel):
    """搜索结果"""

    title: str
    url: str
    snippet: str


class WebSearchTool(BaseTool):
    """网络搜索工具"""

    name = "web_search"
    description = "搜索互联网获取最新信息"
    parameters = [
        ToolParameter(
            name="query",
            type="string",
            description="搜索关键词",
            required=True,
        ),
        ToolParameter(
            name="num_results",
            type="number",
            description="返回结果数量",
            required=False,
        ),
    ]

    def __init__(
        self,
        api_key: Optional[str] = None,
        engine_id: Optional[str] = None,
    ):
        self.api_key = api_key or settings.WEB_SEARCH_API_KEY
        self.engine_id = engine_id or settings.WEB_SEARCH_ENGINE_ID

    async def execute(self, **kwargs) -> ToolResult:
        """执行网络搜索

        Args:
            query: 搜索关键词
            num_results: 返回结果数量

        Returns:
            ToolResult: 搜索结果
        """
        try:
            validated = self.validate_params(**kwargs)
            query = validated["query"]
            num_results = validated.get("num_results", 5)

            # 如果没有配置 API key，返回模拟结果
            if not self.api_key or not self.engine_id:
                return await self._mock_search(query, num_results)

            # 调用 Google Custom Search API
            results = await self._google_search(query, num_results)

            return ToolResult(
                success=True,
                data={
                    "query": query,
                    "results": results,
                },
            )

        except Exception as e:
            return ToolResult(success=False, error=str(e))

    async def _google_search(self, query: str, num_results: int) -> List[Dict[str, str]]:
        """调用 Google Custom Search API

        Args:
            query: 搜索关键词
            num_results: 返回结果数量

        Returns:
            List[Dict[str, str]]: 搜索结果列表
        """
        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            "key": self.api_key,
            "cx": self.engine_id,
            "q": query,
            "num": min(num_results, 10),  # API 限制最多 10 条
        }

        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

        results = []
        for item in data.get("items", []):
            results.append({
                "title": item.get("title", ""),
                "url": item.get("link", ""),
                "snippet": item.get("snippet", ""),
            })

        return results

    async def _mock_search(self, query: str, num_results: int) -> ToolResult:
        """模拟搜索（用于开发和测试）

        Args:
            query: 搜索关键词
            num_results: 返回结果数量

        Returns:
            ToolResult: 模拟的搜索结果
        """
        mock_results = [
            {
                "title": f"关于'{query}'的搜索结果 {i+1}",
                "url": f"https://example.com/result{i+1}",
                "snippet": f"这是关于{query}的第{i+1}条搜索结果摘要...",
            }
            for i in range(min(num_results, 3))
        ]

        return ToolResult(
            success=True,
            data={
                "query": query,
                "results": mock_results,
                "note": "这是模拟搜索结果（未配置搜索 API）",
            },
        )
