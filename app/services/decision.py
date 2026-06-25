"""决策引擎"""

import json
from typing import Dict, List, Optional

from app.ai.base import AIMessage, AIResponse, BaseAIAdapter, ToolCall
from app.services.tool_manager import tool_manager


class DecisionEngine:
    """决策引擎

    负责分析用户问题，决定是否需要调用工具，并处理工具调用流程。
    """

    # 决策提示词模板
    DECISION_PROMPT = """你是一个智能助手的决策引擎。你的任务是分析用户的问题，决定是否需要调用工具来获取信息。

可用工具：
{tools_description}

请分析用户的问题，如果需要调用工具，返回工具调用请求；如果不需要，直接回答。

注意事项：
1. 只有当问题需要外部信息（如最新数据、专业知识库、文件内容等）时才调用工具
2. 对于一般性问题、闲聊、简单解释等，直接回答即可
3. 如果需要调用工具，选择最合适的工具和参数

请以 JSON 格式返回你的决策：
- 如果不需要工具：{{"need_tool": false, "answer": "你的回答"}}
- 如果需要工具：{{"need_tool": true, "tool_calls": [{{"name": "工具名", "arguments": {{"参数名": "参数值"}}}}]}}"""

    def __init__(self, ai_adapter: BaseAIAdapter):
        self.ai_adapter = ai_adapter

    async def analyze(
        self,
        question: str,
        system_prompt: Optional[str] = None,
        available_tools: Optional[List[str]] = None,
    ) -> Dict:
        """分析用户问题

        Args:
            question: 用户问题
            system_prompt: 系统提示词
            available_tools: 可用工具列表

        Returns:
            Dict: 决策结果
                - need_tool: 是否需要工具
                - answer: 回答（不需要工具时）
                - tool_calls: 工具调用列表（需要工具时）
        """
        # 获取工具描述
        tools_description = self._get_tools_description(available_tools)

        # 构建提示词
        prompt = self.DECISION_PROMPT.format(tools_description=tools_description)

        # 构建消息
        messages = [
            AIMessage(role="system", content=prompt),
        ]
        if system_prompt:
            messages.append(AIMessage(role="system", content=system_prompt))
        messages.append(AIMessage(role="user", content=question))

        # 调用 AI 模型
        response = await self.ai_adapter.chat(
            messages=messages,
            temperature=0.3,  # 低温度以获得更确定的决策
            max_tokens=1000,
        )

        # 解析响应
        return self._parse_decision(response.content)

    async def execute_with_tools(
        self,
        question: str,
        tool_calls: List[Dict],
        system_prompt: Optional[str] = None,
    ) -> str:
        """执行工具调用并生成最终回答

        Args:
            question: 用户问题
            tool_calls: 工具调用列表
            system_prompt: 系统提示词

        Returns:
            str: 最终回答
        """
        # 执行工具调用
        tool_results = []
        for call in tool_calls:
            tool_name = call["name"]
            arguments = call.get("arguments", {})
            result = await tool_manager.execute(tool_name, **arguments)
            tool_results.append({
                "tool": tool_name,
                "success": result.success,
                "data": result.data if result.success else result.error,
            })

        # 构建提示词
        prompt = f"""基于以下工具调用结果，回答用户的问题。

用户问题：{question}

工具调用结果：
{json.dumps(tool_results, ensure_ascii=False, indent=2)}

请提供准确、有用的回答。如果工具调用失败，请说明原因并尝试提供其他帮助。"""

        # 构建消息
        messages = [
            AIMessage(role="system", content=prompt),
        ]
        if system_prompt:
            messages.append(AIMessage(role="system", content=system_prompt))
        messages.append(AIMessage(role="user", content=question))

        # 调用 AI 模型生成回答
        response = await self.ai_adapter.chat(
            messages=messages,
            temperature=0.7,
            max_tokens=2000,
        )

        return response.content

    def _get_tools_description(self, tool_names: Optional[List[str]] = None) -> str:
        """获取工具描述

        Args:
            tool_names: 工具名称列表

        Returns:
            str: 工具描述
        """
        definitions = tool_manager.get_definitions(tool_names)

        if not definitions:
            return "无可用工具"

        descriptions = []
        for defn in definitions:
            desc = f"- {defn.name}: {defn.description}"
            if defn.parameters.get("properties"):
                params = []
                for param_name, param_info in defn.parameters["properties"].items():
                    params.append(f"  - {param_name}: {param_info.get('description', '')}")
                desc += "\n" + "\n".join(params)
            descriptions.append(desc)

        return "\n".join(descriptions)

    def _parse_decision(self, content: str) -> Dict:
        """解析 AI 决策响应

        Args:
            content: AI 响应内容

        Returns:
            Dict: 决策结果
        """
        try:
            # 尝试提取 JSON
            json_start = content.find("{")
            json_end = content.rfind("}") + 1
            if json_start != -1 and json_end > json_start:
                json_str = content[json_start:json_end]
                decision = json.loads(json_str)

                # 验证格式
                if "need_tool" in decision:
                    if decision["need_tool"]:
                        return {
                            "need_tool": True,
                            "tool_calls": decision.get("tool_calls", []),
                        }
                    else:
                        return {
                            "need_tool": False,
                            "answer": decision.get("answer", ""),
                        }

            # 如果解析失败，假设不需要工具
            return {
                "need_tool": False,
                "answer": content,
            }

        except json.JSONDecodeError:
            # JSON 解析失败，假设不需要工具
            return {
                "need_tool": False,
                "answer": content,
            }


# 全局决策引擎实例（需要在 AI 适配器初始化后设置）
decision_engine: Optional[DecisionEngine] = None


def init_decision_engine(ai_adapter: BaseAIAdapter) -> DecisionEngine:
    """初始化决策引擎

    Args:
        ai_adapter: AI 适配器

    Returns:
        DecisionEngine: 决策引擎实例
    """
    global decision_engine
    decision_engine = DecisionEngine(ai_adapter)
    return decision_engine
