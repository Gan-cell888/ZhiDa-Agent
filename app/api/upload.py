"""文件上传 API"""

import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, File

from app.config import settings

router = APIRouter(prefix="/api", tags=["upload"])

# 上传目录
UPLOAD_DIR = settings.DATA_DIR / "uploads"

# 允许的文件类型
ALLOWED_TYPES = {
    "image/jpeg", "image/png", "image/gif", "image/webp",
    "application/pdf",
    "text/plain",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

# 最大文件大小 10MB
MAX_FILE_SIZE = 10 * 1024 * 1024


@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """上传文件

    Args:
        file: 上传的文件

    Returns:
        dict: 文件信息（id, name, type, size）
    """
    # 检查文件类型
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型: {file.content_type}",
        )

    # 读取文件内容
    content = await file.read()

    # 检查文件大小
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="文件大小超过 10MB 限制",
        )

    # 生成文件 ID 和保存路径
    file_id = f"file_{uuid.uuid4().hex[:8]}"
    ext = Path(file.filename).suffix if file.filename else ""
    save_path = UPLOAD_DIR / f"{file_id}{ext}"

    # 确保目录存在
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    # 保存文件
    with open(save_path, "wb") as f:
        f.write(content)

    return {
        "id": file_id,
        "name": file.filename,
        "type": file.content_type,
        "size": len(content),
    }
