# ZhiDa-Agent 法律问答系统设计文档

**创建日期：** 2026-06-25
**版本：** 1.0
**状态：** 设计完成

---

## 1. 概述

### 1.1 项目目标

构建一个法律领域的智能问答系统，能够：
- 接收用户问题
- 自主判断是否需要使用工具
- 调用工具获取信息（如需要）
- 返回专业的法律解答

### 1.2 核心特性

- **角色系统**：用户可创建自定义专家角色，针对不同法律领域
- **工具集成**：支持网络搜索、法律数据库查询、文件读取
- **可插拔 AI**：支持接入不同 AI 模型（OpenAI、Claude、自定义 API）
- **Web 界面**：提供友好的用户交互界面

---

## 2. 系统架构

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────────┐
│                    ZhiDa-Agent 系统架构                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────┐      ┌─────────────┐      ┌─────────────┐ │
│  │   Web UI    │ ──── │  FastAPI    │ ──── │  决策引擎   │ │
│  │  (前端)     │      │  (后端)     │      │  (AI 模型)  │ │
│  └─────────────┘      └─────────────┘      └─────────────┘ │
│                              │                    │         │
│                              ▼                    ▼         │
│                    ┌─────────────┐      ┌─────────────┐    │
│                    │  工具管理器 │      │  AI 适配器  │    │
│                    └─────────────┘      └─────────────┘    │
│                              │                    │         │
│         ┌────────────────────┼────────────────────┤         │
│         ▼                    ▼                    ▼         │
│  ┌─────────────┐      ┌─────────────┐      ┌─────────────┐ │
│  │ 网络搜索   │      │ 法律数据库  │      │ 文件读取    │ │
│  │   工具     │      │   查询工具  │      │   工具      │ │
│  └─────────────┘      └─────────────┘      └─────────────┘ │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 核心组件

| 组件 | 职责 | 主要接口 |
|------|------|----------|
| Web UI | 用户交互界面 | 对话展示、角色选择 |
| FastAPI 后端 | 请求处理和协调 | HTTP API 端点 |
| 决策引擎 | 分析问题，决定工具使用 | `analyze(question, role)` |
| 工具管理器 | 管理和调用工具 | `execute(tool_name, params)` |
| AI 适配器 | 统一 AI 模型接口 | `chat(messages)` |
| 角色管理器 | 管理角色配置 | CRUD 操作 |

---

## 3. 数据流设计

### 3.1 请求处理流程

```
用户提问
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│  1. 用户选择角色（如：法律顾问、医疗专家等）            │
│       │                                                 │
│       ▼                                                 │
│  2. 加载角色配置（system_prompt、可用工具等）            │
│       │                                                 │
│       ▼                                                 │
│  3. 分析问题意图                                        │
│       │                                                 │
│       ▼                                                 │
│  4. 判断是否需要工具                                    │
│       │                                                 │
│       ├─── 不需要 ──▶ 直接调用 AI 模型生成答案         │
│       │                                                 │
│       └─── 需要 ──▶ 从角色可用工具中选择                │
│                        │                                │
│                        ▼                                │
│                   5. 调用工具获取信息                    │
│                        │                                │
│                        ▼                                │
│                   6. 整合工具结果和 AI 能力              │
│                        │                                │
│                        ▼                                │
│                   7. 生成最终答案                        │
│                                                         │
└─────────────────────────────────────────────────────────┘
    │
    ▼
返回答案给用户
```

### 3.2 角色系统

**角色配置结构：**

```json
{
  "id": "role_001",
  "name": "法律顾问",
  "description": "专业法律咨询专家，擅长合同审查和法律风险评估",
  "system_prompt": "你是一位专业的法律顾问，具有丰富的法律知识和实践经验...",
  "tools": ["legal_database", "file_reader"],
  "model": "openai/gpt-4",
  "created_at": "2026-06-25T10:00:00Z"
}
```

**角色管理功能：**
- 创建新角色
- 编辑角色配置
- 删除角色
- 列出所有角色
- 选择角色进行对话

---

## 4. 项目结构

```
ZhiDa-Agent/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 应用入口
│   ├── config.py            # 配置管理
│   │
│   ├── models/              # 数据模型
│   │   ├── __init__.py
│   │   ├── role.py          # 角色模型
│   │   ├── conversation.py  # 对话模型
│   │   └── message.py       # 消息模型
│   │
│   ├── services/            # 业务逻辑
│   │   ├── __init__.py
│   │   ├── decision.py      # 决策引擎
│   │   ├── role.py          # 角色管理
│   │   └── conversation.py  # 对话管理
│   │
│   ├── tools/               # 工具实现
│   │   ├── __init__.py
│   │   ├── base.py          # 工具基类
│   │   ├── web_search.py    # 网络搜索
│   │   ├── legal_db.py      # 法律数据库
│   │   └── file_reader.py   # 文件读取
│   │
│   ├── ai/                  # AI 模型适配
│   │   ├── __init__.py
│   │   ├── base.py          # 适配器基类
│   │   ├── openai.py        # OpenAI 适配器
│   │   ├── claude.py        # Claude 适配器
│   │   └── custom.py        # 自定义 API 适配器
│   │
│   └── api/                 # API 路由
│       ├── __init__.py
│       ├── chat.py          # 对话 API
│       └── role.py          # 角色 API
│
├── frontend/                # 前端代码
│   ├── index.html
│   ├── css/
│   └── js/
│
├── data/                    # 数据存储
│   ├── roles.json           # 角色配置
│   └── conversations.db     # 对话历史
│
├── tests/                   # 测试代码
│   ├── unit/
│   ├── integration/
│   └── e2e/
│
├── requirements.txt         # Python 依赖
└── README.md                # 项目文档
```

---

## 5. 技术栈

### 5.1 后端

| 技术 | 用途 | 版本 |
|------|------|------|
| Python | 主要编程语言 | 3.11+ |
| FastAPI | Web 框架 | 0.100+ |
| SQLite | 数据存储 | 内置 |
| Pydantic | 数据验证 | 2.0+ |
| httpx | HTTP 客户端 | 0.24+ |

### 5.2 前端

| 技术 | 用途 |
|------|------|
| HTML/CSS/JS | 基础界面 |
| Fetch API | HTTP 请求 |

### 5.3 AI 模型

| 适配器 | 支持模型 |
|--------|----------|
| OpenAI | GPT-4, GPT-3.5-turbo |
| Claude | Claude-3-opus, Claude-3-sonnet |
| Custom | 任意 OpenAI 兼容 API |

---

## 6. API 设计

### 6.1 对话 API

```http
POST /api/chat
Content-Type: application/json

{
  "role_id": "role_001",
  "message": "合同中的违约金条款如何约定才有效？",
  "conversation_id": "conv_123"  // 可选，续接对话
}

Response:
{
  "answer": "根据《民法典》相关规定...",
  "tools_used": ["legal_database"],
  "conversation_id": "conv_123"
}
```

### 6.2 角色 API

```http
# 创建角色
POST /api/roles
{
  "name": "劳动法专家",
  "description": "专注于劳动争议和劳动合同",
  "system_prompt": "...",
  "tools": ["legal_database", "web_search"],
  "model": "openai/gpt-4"
}

# 获取角色列表
GET /api/roles

# 获取单个角色
GET /api/roles/{role_id}

# 更新角色
PUT /api/roles/{role_id}

# 删除角色
DELETE /api/roles/{role_id}
```

---

## 7. 错误处理

### 7.1 错误类型和处理策略

| 错误类型 | 处理策略 | 用户提示 |
|----------|----------|----------|
| AI 模型调用失败 | 重试 3 次，降级到备用模型 | "AI 服务暂时不可用，请稍后重试" |
| 工具调用失败 | 记录日志，尝试备用工具 | "工具 X 暂时不可用" |
| 输入验证失败 | 返回具体错误 | "请输入有效的问题" |
| 角色不存在 | 返回 404 | "角色不存在" |
| 系统异常 | 记录日志，返回 500 | "系统错误，请联系管理员" |

### 7.2 重试机制

```python
async def retry_with_fallback(func, max_retries=3):
    for attempt in range(max_retries):
        try:
            return await func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(2 ** attempt)  # 指数退避
```

---

## 8. 测试策略

### 8.1 测试类型

| 类型 | 覆盖范围 | 工具 | 目标覆盖率 |
|------|----------|------|------------|
| 单元测试 | 各组件独立功能 | pytest | 80%+ |
| 集成测试 | 组件间协作 | pytest + httpx | 60%+ |
| 端到端测试 | 完整用户流程 | Playwright | 关键路径 |

### 8.2 关键测试场景

**单元测试：**
- 角色配置验证
- 工具调用逻辑
- AI 适配器接口
- 数据模型验证

**集成测试：**
- API 端点测试
- 决策引擎流程
- 工具管理器集成

**端到端测试：**
- 创建角色 → 对话 → 获取答案
- 工具调用流程
- 错误处理流程

---

## 9. 部署方案

### 9.1 开发环境

```bash
# 安装依赖
pip install -r requirements.txt

# 启动开发服务器
uvicorn app.main:app --reload --port 8000

# 访问界面
http://localhost:8000
```

### 9.2 生产环境

```bash
# 使用 Gunicorn + Uvicorn
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker

# 或使用 Docker
docker build -t zhida-agent .
docker run -p 8000:8000 zhida-agent
```

---

## 10. 后续演进

### 10.1 短期（1-2 个月）

- 完善前端界面
- 添加更多工具（案例检索、法规更新）
- 优化 AI 提示词

### 10.2 中期（3-6 个月）

- 支持多轮对话上下文
- 添加对话历史导出
- 实现知识库管理

### 10.3 长期（6-12 个月）

- 支持语音交互
- 实现多语言支持
- 构建插件市场

---

## 附录

### A. 术语表

| 术语 | 定义 |
|------|------|
| 角色 | 预定义的专家配置，包含系统提示词、可用工具等 |
| 决策引擎 | 分析用户问题并决定是否调用工具的组件 |
| 工具 | 可调用的外部服务或功能模块 |
| AI 适配器 | 统一不同 AI 模型接口的组件 |

### B. 参考资料

- FastAPI 文档：https://fastapi.tiangolo.com
- OpenAI API 文档：https://platform.openai.com/docs
- Anthropic Claude API：https://docs.anthropic.com
