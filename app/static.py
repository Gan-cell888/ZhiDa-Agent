"""静态文件服务"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

# 前端目录
FRONTEND_DIR = Path(__file__).parent.parent / "frontend"


def setup_static_files(app: FastAPI) -> None:
    """配置静态文件服务"""

    # 检查前端目录是否存在
    if FRONTEND_DIR.exists():
        # 挂载静态文件
        app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
