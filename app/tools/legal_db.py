"""法律数据库查询工具"""

from typing import Any, Dict, List, Optional

from app.tools.base import BaseTool, ToolParameter, ToolResult


# 模拟法律数据库
MOCK_LAWS = {
    "民法典": {
        "合同编": {
            "第五百八十五条": {
                "title": "违约金",
                "content": "当事人可以约定一方违约时应当根据违约情况向对方支付一定数额的违约金，也可以约定因违约产生的损失赔偿额的计算方法。",
                "category": "合同",
            },
            "第五百八十六条": {
                "title": "定金",
                "content": "当事人可以约定一方向对方给付定金作为债权的担保。定金合同自实际交付定金时成立。",
                "category": "合同",
            },
        },
        "物权编": {
            "第二百零九条": {
                "title": "不动产物权登记",
                "content": "不动产物权的设立、变更、转让和消灭，经依法登记，发生效力；未经登记，不发生效力，但是法律另有规定的除外。",
                "category": "物权",
            },
        },
    },
    "劳动法": {
        "第三章": {
            "第二十六条": {
                "title": "劳动合同无效",
                "content": "下列劳动合同无效：（一）违反法律、行政法规的劳动合同；（二）采取欺诈、威胁等手段订立的劳动合同。",
                "category": "劳动",
            },
        },
    },
    "刑法": {
        "第二编": {
            "第二百三十二条": {
                "title": "故意杀人罪",
                "content": "故意杀人的，处死刑、无期徒刑或者十年以上有期徒刑；情节较轻的，处三年以上十年以下有期徒刑。",
                "category": "刑事",
            },
        },
    },
}

MOCK_CASES = [
    {
        "id": "case_001",
        "title": "张某诉李某违约金纠纷案",
        "court": "北京市朝阳区人民法院",
        "date": "2024-03-15",
        "summary": "关于违约金过高的认定标准",
        "keywords": ["违约金", "合同", "过高"],
    },
    {
        "id": "case_002",
        "title": "王某诉某公司劳动争议案",
        "court": "上海市浦东新区人民法院",
        "date": "2024-02-20",
        "summary": "关于劳动合同解除的经济补偿",
        "keywords": ["劳动", "解除", "经济补偿"],
    },
    {
        "id": "case_003",
        "title": "赵某诉钱某房屋买卖合同纠纷案",
        "court": "广州市天河区人民法院",
        "date": "2024-01-10",
        "summary": "关于房屋买卖合同的效力认定",
        "keywords": ["房屋", "买卖", "合同效力"],
    },
]


class LegalDBTool(BaseTool):
    """法律数据库查询工具"""

    name = "legal_database"
    description = "查询法律法规、司法解释和案例"
    parameters = [
        ToolParameter(
            name="query",
            type="string",
            description="查询关键词",
            required=True,
        ),
        ToolParameter(
            name="type",
            type="string",
            description="查询类型：law（法规）或 case（案例）",
            required=False,
            enum=["law", "case"],
        ),
        ToolParameter(
            name="category",
            type="string",
            description="法律类别：合同、劳动、刑事、物权等",
            required=False,
        ),
    ]

    async def execute(self, **kwargs) -> ToolResult:
        """执行法律数据库查询

        Args:
            query: 查询关键词
            type: 查询类型（law/case）
            category: 法律类别

        Returns:
            ToolResult: 查询结果
        """
        try:
            validated = self.validate_params(**kwargs)
            query = validated["query"]
            query_type = validated.get("type", "law")
            category = validated.get("category")

            if query_type == "case":
                results = self._search_cases(query)
            else:
                results = self._search_laws(query, category)

            return ToolResult(
                success=True,
                data={
                    "query": query,
                    "type": query_type,
                    "results": results,
                    "total": len(results),
                },
            )

        except Exception as e:
            return ToolResult(success=False, error=str(e))

    def _search_laws(self, query: str, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """搜索法律法规

        Args:
            query: 查询关键词
            category: 法律类别

        Returns:
            List[Dict[str, Any]]: 法律条文列表
        """
        results = []

        for law_name, chapters in MOCK_LAWS.items():
            for chapter_name, articles in chapters.items():
                for article_id, article in articles.items():
                    # 关键词匹配
                    if query in article["title"] or query in article["content"]:
                        # 类别过滤
                        if category and article["category"] != category:
                            continue

                        results.append({
                            "law": law_name,
                            "chapter": chapter_name,
                            "article": article_id,
                            "title": article["title"],
                            "content": article["content"],
                            "category": article["category"],
                        })

        return results

    def _search_cases(self, query: str) -> List[Dict[str, Any]]:
        """搜索案例

        Args:
            query: 查询关键词

        Returns:
            List[Dict[str, Any]]: 案例列表
        """
        results = []
        query_lower = query.lower()

        for case in MOCK_CASES:
            # 关键词匹配（支持部分匹配，而非仅精确关键词）
            if (
                query in case["title"]
                or query in case["summary"]
                or any(query in kw or query_lower in kw.lower() for kw in case["keywords"])
            ):
                results.append(case)

        return results
