# ZhiDa-Agent - 专业智能问答系统

<div align="center">

![Version](https://img.shields.io/badge/version-1.0.0-blue)
![Python](https://img.shields.io/badge/python-3.10+-green)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109.0-009688)
![License](https://img.shields.io/badge/license-MIT-yellow)

**一个支持多 AI 供应商、多角色、多工具的专业智能问答系统**

[功能特性](#功能特性) • [快速开始](#快速开始) • [架构设计](#架构设计) • [API 文档](#api-文档)

</div>

---

## 📖 项目简介

ZhiDa-Agent 是一个专业领域的智能问答系统，支持接入多种 AI 模型供应商（OpenAI、Claude、自定义 API），通过角色扮演和工具调用，为用户提供专业、精准的问答服务。

### 🎯 核心定位

- **多供应商支持** - OpenAI、Claude、自定义 OpenAI 兼容 API
- **角色系统** - 可自定义专家角色，每个角色有独立的提示词和工具配置
- **工具扩展** - 内置网络搜索、专业数据库、文件读取等工具
- **现代化前端** - 深色/浅色主题切换，响应式设计，流式输出

---

## ✨ 功能特性

### 🤖 AI 对话

- **多轮对话** - 支持上下文理解的连续对话
- **流式输出** - 打字机效果逐字显示回复
- **Markdown 渲染** - 完整支持代码高亮、表格、列表等格式
- **文件上传** - 支持图片、PDF、文本等文件分析
- **网页搜索** - 可选启用网络搜索获取实时信息

### 👥 角色管理

- **自定义角色** - 创建具有不同专业背景的 AI 专家
- **系统提示词** - 为每个角色定义独特的行为和能力
- **工具配置** - 为角色分配不同的可用工具
- **角色切换** - 随时切换不同角色进行对话

### 🔧 工具系统

| 工具 | 功能 |
|------|------|
| `web_search` | 网络搜索，获取实时信息 |
| `legal_database` | 专业数据库查询 |
| `file_reader` | 文件内容读取和分析 |

### 🎨 界面特性

- **深色/浅色主题** - 支持 ChatGPT 风格的浅色主题
- **响应式设计** - 适配桌面、平板、手机
- **供应商管理** - 可视化管理 API 连接，支持测试、切换、断开
- **对话导出** - 一键导出对话为 Markdown 文件
- **消息操作** - 支持复制、删除、重新生成消息

---

## 🚀 快速开始

### 环境要求

- Python 3.10+
- pip

### 安装步骤

```bash
# 1. 克隆项目
git clone https://github.com/your-username/ZhiDa-Agent.git
cd ZhiDa-Agent

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入你的 API Key

# 4. 启动服务
python -m uvicorn app.main:app --reload
```

### 访问应用

- **应用首页**: http://localhost:8000
- **API 文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health

---

## 🏗️ 架构设计

### 项目结构

```
ZhiDa-Agent/
├── app/                        # 后端应用
│   ├── api/                    # API 路由
│   │   ├── chat.py            # 对话 API
│   │   ├── role.py            # 角色 API
│   │   ├── settings.py        # 设置 API
│   │   └── upload.py          # 文件上传 API
│   ├── ai/                     # AI 适配器
│   │   ├── base.py            # 适配器基类
│   │   ├── openai.py          # OpenAI 适配器
│   │   ├── claude.py          # Claude 适配器
│   │   └── custom.py          # 自定义 API 适配器
│   ├── models/                 # 数据模型
│   │   ├── conversation.py    # 对话模型
│   │   └── role.py            # 角色模型
│   ├── services/               # 业务服务
│   │   ├── conversation.py    # 对话服务
│   │   ├── role.py            # 角色服务
│   │   ├── decision.py        # 决策引擎
│   │   ├── api_keys.py        # API Key 管理
│   │   └── tool_manager.py    # 工具管理
│   ├── tools/                  # 内置工具
│   │   ├── web_search.py      # 网络搜索
│   │   ├── legal_db.py        # 专业数据库
│   │   └── file_reader.py     # 文件读取
│   ├── config.py              # 配置管理
│   ├── main.py                # 应用入口
│   └── static.py              # 静态文件服务
├── frontend/                   # 前端资源
│   ├── css/                   # 样式文件
│   │   ├── base.css           # 基础样式
│   │   ├── layout.css         # 布局样式
│   │   ├── components.css     # 组件样式
│   │   ├── messages.css       # 消息样式
│   │   ├── theme-light.css    # 浅色主题
│   │   └── responsive.css     # 响应式样式
│   ├── js/                    # JavaScript
│   │   ├── modules/           # 功能模块
│   │   │   ├── config.js      # 配置管理
│   │   │   ├── api.js         # API 请求
│   │   │   ├── ui.js          # UI 工具
│   │   │   ├── theme.js       # 主题管理
│   │   │   ├── chat.js        # 聊天功能
│   │   │   ├── messages.js    # 消息渲染
│   │   │   ├── settings.js    # 设置管理
│   │   │   ├── providers.js   # 供应商管理
│   │   │   └── upload.js      # 文件上传
│   │   └── app.js             # 主入口
│   └── index.html             # 主页面
├── data/                       # 数据存储
│   ├── roles.json             # 角色配置
│   ├── conversations.db       # 对话数据库
│   ├── api_keys.json          # API Key 存储
│   └── uploads/               # 上传文件
├── tests/                      # 测试文件
├── docs/                       # 文档
├── requirements.txt            # Python 依赖
└── .env.example                # 环境变量示例
```

### 技术栈

| 层级 | 技术 |
|------|------|
| **后端框架** | FastAPI |
| **数据验证** | Pydantic |
| **数据库** | SQLite (aiosqlite) |
| **AI SDK** | OpenAI SDK, Anthropic SDK |
| **前端** | Vanilla JS, CSS3 |
| **Markdown** | marked.js, highlight.js |

### 数据流

```
用户输入 → 前端 → API 路由 → 决策引擎 → AI 适配器 → 模型 API
                ↓
            工具调用（可选）
                ↓
            流式响应 → 前端渲染
```

---

## 📚 API 文档

### 核心端点

| 方法 | 路径 | 描述 |
|------|------|------|
| `POST` | `/api/chat` | 发送消息（非流式） |
| `POST` | `/api/chat/stream` | 发送消息（流式） |
| `GET` | `/api/conversations` | 获取对话列表 |
| `GET` | `/api/conversations/{id}` | 获取对话详情 |
| `DELETE` | `/api/conversations/{id}` | 删除对话 |
| `DELETE` | `/api/conversations` | 清空所有对话 |
| `GET` | `/api/roles` | 获取角色列表 |
| `POST` | `/api/roles` | 创建角色 |
| `PUT` | `/api/roles/{id}` | 更新角色 |
| `DELETE` | `/api/roles/{id}` | 删除角色 |
| `POST` | `/api/upload` | 上传文件 |
| `POST` | `/api/save-config` | 保存 API 配置 |
| `POST` | `/api/test-connection` | 测试 API 连接 |
| `POST` | `/api/disconnect` | 断开 API 连接 |
| `GET` | `/api/api-keys` | 获取已配置的供应商 |
| `POST` | `/api/api-keys/{provider}` | 保存 API Key |
| `DELETE` | `/api/api-keys/{provider}` | 删除 API Key |

### 请求示例

```json
// 发送消息
POST /api/chat
{
    "role_id": "role_001",
    "message": "什么是合同法？",
    "conversation_id": null,
    "files": [],
    "use_web_search": false
}

// 创建角色
POST /api/roles
{
    "name": "法律顾问",
    "description": "专业法律咨询专家",
    "system_prompt": "你是一位专业的法律顾问...",
    "tools": ["legal_database", "web_search"]
}
```

---

## ⚙️ 配置说明

### 环境变量

```bash
# AI 模型配置
DEFAULT_AI_PROVIDER=openai

# OpenAI 配置
OPENAI_API_KEY=your_openai_api_key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_DEFAULT_MODEL=gpt-4

# Claude 配置
ANTHROPIC_API_KEY=your_anthropic_api_key
CLAUDE_DEFAULT_MODEL=claude-3-sonnet-20240229

# 自定义 API 配置
CUSTOM_API_KEY=your_custom_api_key
CUSTOM_API_BASE_URL=https://api.example.com/v1
CUSTOM_API_MODEL=your_model_name

# 应用配置
DEBUG=true
HOST=0.0.0.0
PORT=8000
```

---

## 🧪 测试

```bash
# 运行所有测试
pytest

# 运行单元测试
pytest tests/unit/

# 运行集成测试
pytest tests/integration/

# 运行端到端测试
pytest tests/e2e/

# 生成覆盖率报告
pytest --cov=app --cov-report=html
```

---

## 📦 依赖

```
# Web 框架
fastapi==0.109.0
uvicorn[standard]==0.27.0

# 数据验证
pydantic==2.5.3
pydantic-settings>=2.0.0

# HTTP 客户端
httpx==0.26.0

# AI 模型 SDK
openai==1.7.1
anthropic==0.18.0

# 数据库
aiosqlite==0.19.0

# 文件处理
python-multipart>=0.0.6

# 测试
pytest==7.4.4
pytest-asyncio==0.23.3
pytest-cov==4.1.0

# 工具
python-dotenv==1.0.0
```

---

## 🛠️ 开发指南

### 添加新工具

1. 在 `app/tools/` 目录创建新工具类
2. 继承 `BaseTool` 基类
3. 实现 `execute` 方法
4. 在 `app/api/chat.py` 中注册工具

### 添加新 AI 适配器

1. 在 `app/ai/` 目录创建新适配器类
2. 继承 `BaseAIAdapter` 基类
3. 实现 `chat` 和 `validate` 方法
4. 在配置中添加新的 provider

### 前端模块开发

1. 在 `frontend/js/modules/` 创建新模块
2. 在 `index.html` 中添加 script 标签
3. 遵循现有模块的命名和结构规范

---

## 🚢 部署

### Docker 部署

```bash
# 构建镜像
docker build -t zhida-agent .

# 运行容器
docker run -p 8000:8000 -v ./data:/app/data zhida-agent
```

### 生产环境

```bash
# 使用 Gunicorn
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
```

---

## 🤝 贡献指南

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

---

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

---

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 高性能 Python Web 框架
- [OpenAI](https://openai.com/) - GPT 模型 API
- [Anthropic](https://anthropic.com/) - Claude 模型 API
- [marked.js](https://marked.js.org/) - Markdown 解析器
- [highlight.js](https://highlightjs.org/) - 代码高亮库

---

<div align="center">

**⭐ 如果这个项目对你有帮助，请给个 Star！⭐**

</div>
