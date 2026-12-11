"""FastAPI 应用入口"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from app.api.chat import router as chat_router
from app.api.role import router as role_router
from app.api.settings import router as settings_router
from app.api.upload import router as upload_router
from app.config import settings
from app.services import conversation as conversation_module
from app.services import decision as decision_module
from app.services.tool_manager import setup_default_tools
from app.static import setup_static_files

# 前端入口页面
FRONTEND_INDEX = Path(__file__).resolve().parent.parent / "frontend" / "index.html"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：启动时初始化数据库、注册工具、恢复已保存的 API Key"""
    await conversation_module.conversation_service.init_db()
    setup_default_tools()
    decision_module.restore_decision_engine()
    yield


# 创建 FastAPI 应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="专业智能问答系统",
    lifespan=lifespan,
)

# 配置 CORS
# 注意：allow_origins=["*"] 与 allow_credentials=True 组合无效（浏览器会拒绝），
# 全量来源时不应携带凭据。
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 配置静态文件
setup_static_files(app)

# 注册路由
app.include_router(role_router)
app.include_router(chat_router)
app.include_router(settings_router)
app.include_router(upload_router)


@app.get("/")
async def root():
    """根路径：返回前端页面（无构建步骤，直接提供静态 HTML）"""
    if FRONTEND_INDEX.exists():
        return FileResponse(FRONTEND_INDEX, media_type="text/html; charset=utf-8")
    # 前端缺失时回退为应用信息
    return JSONResponse({
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
    })


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


@app.get("/api/info")
async def app_info():
    """应用信息"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "debug": settings.DEBUG,
        "default_ai_provider": settings.DEFAULT_AI_PROVIDER,
    }
