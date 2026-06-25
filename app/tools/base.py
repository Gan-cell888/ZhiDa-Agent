"""工具基类"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class ToolParameter(BaseModel):
    """工具参数定义"""

    name: str = Field(..., description="参数名称")
    type: str = Field(..., description="参数类型: string/number/boolean/object/array")
    description: str = Field(..., description="参数描述")
    required: bool = Field(default=False, description="是否必需")
    enum: Optional[list] = Field(None, description="可选值列表")


class ToolResult(BaseModel):
    """工具执行结果"""

    success: bool = Field(..., description="是否成功")
    data: Any = Field(None, description="返回数据")
    error: Optional[str] = Field(None, description="错误信息")


class BaseTool(ABC):
    """工具基类"""

    name: str = "base_tool"
    description: str = "基础工具"
    parameters: list[ToolParameter] = []

    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        """执行工具

        Args:
            **kwargs: 工具参数

        Returns:
            ToolResult: 执行结果
        """
        pass

    def get_schema(self) -> dict:
        """获取工具的 JSON Schema（用于 AI 模型）

        Returns:
            dict: JSON Schema
        """
        properties = {}
        required = []

        for param in self.parameters:
            prop = {
                "type": param.type,
                "description": param.description,
            }
            if param.enum:
                prop["enum"] = param.enum
            properties[param.name] = prop
            if param.required:
                required.append(param.name)

        return {
            "type": "object",
            "properties": properties,
            "required": required,
        }

    def validate_params(self, **kwargs) -> Dict[str, Any]:
        """验证参数

        Args:
            **kwargs: 工具参数

        Returns:
            Dict[str, Any]: 验证后的参数

        Raises:
            ValueError: 参数验证失败
        """
        validated = {}

        for param in self.parameters:
            value = kwargs.get(param.name)

            # 检查必需参数
            if param.required and value is None:
                raise ValueError(f"缺少必需参数: {param.name}")

            # 设置默认值
            if value is None:
                continue

            # 类型检查（简单实现）
            if param.type == "string" and not isinstance(value, str):
                raise ValueError(f"参数 {param.name} 必须是字符串类型")
            elif param.type == "number" and not isinstance(value, (int, float)):
                raise ValueError(f"参数 {param.name} 必须是数字类型")
            elif param.type == "boolean" and not isinstance(value, bool):
                raise ValueError(f"参数 {param.name} 必须是布尔类型")

            # 枚举检查
            if param.enum and value not in param.enum:
                raise ValueError(f"参数 {param.name} 必须是以下值之一: {param.enum}")

            validated[param.name] = value

        return validated
