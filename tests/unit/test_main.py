"""测试 FastAPI 应用"""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


def test_root(client):
    """测试根路径（返回前端页面）"""
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "ZhiDa-Agent" in response.text


def test_health_check(client):
    """测试健康检查"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_app_info(client):
    """测试应用信息"""
    response = client.get("/api/info")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "ZhiDa-Agent"
    assert "version" in data
    assert "debug" in data
    assert "default_ai_provider" in data
