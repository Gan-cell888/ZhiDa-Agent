"""设置 API 路由"""

from pydantic import BaseModel
from fastapi import APIRouter, HTTPException
import httpx

from app.services.api_keys import api_key_service

router = APIRouter(prefix="/api", tags=["settings"])


class TestConnectionRequest(BaseModel):
    """测试连接请求"""
    provider: str
    api_key: str
    base_url: str = ""
    model: str = ""


class TestConnectionResponse(BaseModel):
    """测试连接响应"""
    success: bool
    error: str = ""
    details: str = ""


class SaveConfigRequest(BaseModel):
    """保存配置请求"""
    provider: str
    api_key: str
    base_url: str = ""
    model: str = ""


class SaveConfigResponse(BaseModel):
    """保存配置响应"""
    success: bool
    message: str = ""


@router.post("/test-connection", response_model=TestConnectionResponse)
async def test_connection(request: TestConnectionRequest):
    """测试 AI API 连接

    Args:
        request: 测试连接请求

    Returns:
        TestConnectionResponse: 测试结果
    """
    try:
        if request.provider == "openai":
            from openai import AsyncOpenAI

            client = AsyncOpenAI(
                api_key=request.api_key,
                base_url=request.base_url or "https://api.openai.com/v1",
            )
            response = await client.chat.completions.create(
                model=request.model or "gpt-3.5-turbo",
                messages=[{"role": "user", "content": "hi"}],
                max_tokens=5,
            )
            return TestConnectionResponse(success=True)

        elif request.provider == "claude":
            from anthropic import AsyncAnthropic

            client = AsyncAnthropic(api_key=request.api_key)
            response = await client.messages.create(
                model=request.model or "claude-3-5-sonnet-20241022",
                messages=[{"role": "user", "content": "hi"}],
                max_tokens=5,
            )
            return TestConnectionResponse(success=True)

        elif request.provider == "custom":
            # 使用 OpenAI SDK 测试连接
            try:
                from openai import AsyncOpenAI

                # 处理 base_url
                base_url = request.base_url.rstrip("/")

                # 如果 URL 不以 /v1 结尾，自动添加
                if not base_url.endswith("/v1"):
                    base_url = base_url + "/v1"

                client = AsyncOpenAI(
                    api_key=request.api_key,
                    base_url=base_url,
                )

                # 使用传入的模型，如果没有则使用默认
                model = request.model or "mimo-v2.5-pro"

                response = await client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": "hi"}],
                    max_tokens=10,
                )

                return TestConnectionResponse(
                    success=True,
                    details=f"模型: {model}, 使用 tokens: {response.usage.total_tokens if response.usage else 'N/A'}"
                )

            except Exception as e:
                error_msg = str(e)
                # 提取关键错误信息
                if "Authentication" in error_msg or "401" in error_msg:
                    return TestConnectionResponse(
                        success=False,
                        error="认证失败",
                        details="请检查 API Key 是否正确"
                    )
                elif "Connection" in error_msg or "connect" in error_msg.lower():
                    return TestConnectionResponse(
                        success=False,
                        error="连接失败",
                        details=f"无法连接到 {base_url}，请检查网络和 URL"
                    )
                elif "model" in error_msg.lower():
                    return TestConnectionResponse(
                        success=False,
                        error="模型不存在",
                        details=f"模型 {model} 不可用，请检查模型名称"
                    )
                else:
                    return TestConnectionResponse(
                        success=False,
                        error="连接失败",
                        details=error_msg[:200]
                    )

        else:
            return TestConnectionResponse(
                success=False,
                error=f"不支持的提供商: {request.provider}"
            )

    except Exception as e:
        return TestConnectionResponse(
            success=False,
            error=str(e)[:200]
        )


@router.post("/disconnect")
async def disconnect_provider():
    """断开当前 API 连接"""
    from app.services import decision as decision_module
    decision_module.decision_engine = None
    return {"success": True, "message": "已断开连接"}


@router.post("/save-config", response_model=SaveConfigResponse)
async def save_config(request: SaveConfigRequest):
    """保存 API 配置并初始化决策引擎

    Args:
        request: 保存配置请求

    Returns:
        SaveConfigResponse: 保存结果
    """
    try:
        from app.services import decision as decision_module
        from app.services.decision import DecisionEngine
        from app.ai.base import AIMessage, AIResponse, BaseAIAdapter

        class DynamicAIAdapter(BaseAIAdapter):
            """动态 AI 适配器 - 根据配置创建"""

            def __init__(self, provider: str, api_key: str, base_url: str, model: str):
                self.provider = provider
                self.api_key = api_key
                self.base_url = base_url
                self.model = model
                self._client = None

            def _get_client(self):
                if self._client is None:
                    if self.provider in ["openai", "custom"]:
                        from openai import AsyncOpenAI
                        base_url = self.base_url.rstrip("/")
                        if not base_url.endswith("/v1"):
                            base_url = base_url + "/v1"
                        self._client = AsyncOpenAI(
                            api_key=self.api_key,
                            base_url=base_url,
                        )
                    elif self.provider == "claude":
                        from anthropic import AsyncAnthropic
                        self._client = AsyncAnthropic(api_key=self.api_key)
                return self._client

            async def chat(self, messages, tools=None, temperature=0.7, max_tokens=2000):
                client = self._get_client()

                if self.provider in ["openai", "custom"]:
                    # 转换消息格式
                    openai_messages = [
                        {"role": msg.role, "content": msg.content}
                        for msg in messages
                    ]
                    response = await client.chat.completions.create(
                        model=self.model,
                        messages=openai_messages,
                        temperature=temperature,
                        max_tokens=max_tokens,
                    )
                    return AIResponse(
                        content=response.choices[0].message.content,
                    )
                elif self.provider == "claude":
                    # 分离系统消息
                    system_prompt = None
                    claude_messages = []
                    for msg in messages:
                        if msg.role == "system":
                            system_prompt = msg.content
                        else:
                            claude_messages.append({"role": msg.role, "content": msg.content})

                    kwargs = {
                        "model": self.model,
                        "messages": claude_messages,
                        "max_tokens": max_tokens,
                    }
                    if system_prompt:
                        kwargs["system"] = system_prompt

                    response = await client.messages.create(**kwargs)
                    content = response.content[0].text if response.content else ""
                    return AIResponse(content=content)

            async def validate(self):
                try:
                    await self.chat([AIMessage(role="user", content="hi")])
                    return True
                except:
                    return False

        # 创建 AI 适配器
        adapter = DynamicAIAdapter(
            provider=request.provider,
            api_key=request.api_key,
            base_url=request.base_url,
            model=request.model,
        )

        # 创建决策引擎
        decision_module.decision_engine = DecisionEngine(adapter)

        return SaveConfigResponse(
            success=True,
            message="配置已保存，决策引擎已初始化"
        )

    except Exception as e:
        return SaveConfigResponse(
            success=False,
            message=f"保存配置失败: {str(e)[:200]}"
        )


@router.post("/api-keys/{provider}")
async def save_api_key(provider: str, request: SaveConfigRequest):
    """安全保存 API Key

    Args:
        provider: 提供商名称
        request: 配置请求

    Returns:
        dict: 保存结果
    """
    if provider not in ["openai", "claude", "custom"]:
        raise HTTPException(status_code=400, detail="不支持的提供商")

    api_key_service.save_key(
        provider=provider,
        api_key=request.api_key,
        base_url=request.base_url,
        model=request.model,
    )

    return {"success": True, "message": f"{provider} API Key 已安全保存"}


@router.get("/api-keys/{provider}")
async def get_api_key(provider: str):
    """获取掩码后的 API Key 配置

    Args:
        provider: 提供商名称

    Returns:
        dict: 掩码后的配置
    """
    if provider not in ["openai", "claude", "custom"]:
        raise HTTPException(status_code=400, detail="不支持的提供商")

    config = api_key_service.get_masked_key(provider)
    if not config:
        return {"configured": False}

    return {
        "configured": True,
        "api_key": config["api_key"],
        "base_url": config["base_url"],
        "model": config["model"],
    }


@router.delete("/api-keys/{provider}")
async def delete_api_key(provider: str):
    """删除 API Key

    Args:
        provider: 提供商名称

    Returns:
        dict: 删除结果
    """
    if provider not in ["openai", "claude", "custom"]:
        raise HTTPException(status_code=400, detail="不支持的提供商")

    result = api_key_service.delete_key(provider)
    if result:
        return {"success": True, "message": f"{provider} API Key 已删除"}
    else:
        return {"success": False, "message": "未找到配置"}


@router.get("/api-keys")
async def list_api_keys():
    """列出所有已配置的 API 提供商

    Returns:
        dict: 提供商列表
    """
    providers = api_key_service.list_providers()
    return {"providers": providers}
