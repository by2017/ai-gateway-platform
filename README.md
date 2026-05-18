# AI Gateway — AI 中转站

> 统一多模型聚合调度平台，一个入口调用所有国内外大模型

---

## 🚀 快速开始

### 方式一：本地开发

#### 后端

```bash
cd backend

# 创建虚拟环境
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac

# 安装依赖
pip install -r requirements.txt

# 复制环境变量
cp .env.example .env

# 启动后端
python run.py
```

后端启动后访问：
- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

#### 前端

```bash
cd frontend

# 安装依赖
npm install

# 启动前端
npm run dev
```

前端启动后访问：http://localhost:3000

### 方式二：Docker 部署

```bash
docker-compose up -d
```

---

## 📖 使用指南

### 1. 创建 API Key

访问管理控制台 http://localhost:3000 → API Key 管理 → 创建 Key

### 2. 调用模型

使用 OpenAI 兼容格式调用：

```bash
curl http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer sk-your-api-key" \
  -d '{
    "model": "gpt-4o",
    "messages": [
      {"role": "user", "content": "Hello!"}
    ],
    "stream": true
  }'
```

### 3. Python SDK 调用

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="sk-your-api-key",
)

response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Hello!"}],
    stream=True,
)

for chunk in response:
    if chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="")
```

### 4. 切换模型

只需修改 `model` 参数即可切换不同模型：

```python
# 使用 DeepSeek
response = client.chat.completions.create(
    model="deepseek-v3",
    messages=[{"role": "user", "content": "Hello!"}],
)

# 使用 Claude
response = client.chat.completions.create(
    model="claude-3-5-sonnet",
    messages=[{"role": "user", "content": "Hello!"}],
)

# 使用通义千问
response = client.chat.completions.create(
    model="qwen-max",
    messages=[{"role": "user", "content": "Hello!"}],
)
```

---

## 🏗️ 项目结构

```
ai-introduce/
├── prd.md                          # 产品需求文档
├── README.md                       # 项目说明
├── docker-compose.yml              # Docker 编排
│
├── backend/                        # 后端 (Python FastAPI)
│   ├── app/
│   │   ├── main.py                 # 应用入口
│   │   ├── config.py               # 配置管理
│   │   ├── database.py             # 数据库连接
│   │   ├── models.py               # 数据模型 (ORM)
│   │   ├── schemas.py              # Pydantic 模型
│   │   ├── utils.py                # 工具函数
│   │   ├── auth.py                 # 认证鉴权
│   │   ├── router.py               # 智能路由
│   │   ├── rate_limiter.py         # 限流熔断
│   │   ├── billing.py              # 计费统计
│   │   ├── audit.py                # 审计日志
│   │   ├── adapters/               # 模型适配器
│   │   │   ├── base.py             # 适配器基类
│   │   │   ├── openai_adapter.py   # OpenAI 兼容
│   │   │   ├── anthropic_adapter.py# Claude 适配
│   │   │   ├── gemini_adapter.py   # Gemini 适配
│   │   │   └── factory.py          # 适配器工厂
│   │   └── api/                    # API 路由
│   │       ├── proxy.py            # 代理接口 (OpenAI 兼容)
│   │       └── admin.py            # 管理后台 API
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── .env.example
│   └── run.py
│
└── frontend/                       # 前端 (React + Ant Design)
    ├── src/
    │   ├── main.tsx                # 入口
    │   ├── App.tsx                 # 路由布局
    │   ├── index.css               # 全局样式
    │   ├── api/index.ts            # API 封装
    │   └── pages/                  # 页面组件
    │       ├── Dashboard.tsx       # 仪表盘
    │       ├── Models.tsx          # 模型管理
    │       ├── ApiKeys.tsx         # API Key 管理
    │       ├── Routes.tsx          # 路由配置
    │       ├── Usage.tsx           # 用量统计
    │       └── AuditLogs.tsx       # 审计日志
    ├── package.json
    ├── vite.config.ts
    └── index.html
```

---

## 🔌 支持的模型

| 厂商 | 模型 | 协议 |
|------|------|------|
| OpenAI | GPT-4o, GPT-4o-mini, GPT-4-turbo, GPT-5.5, GPT-5.5-mini, o1, o3, o4-mini | OpenAI API |
| Anthropic | Claude 3.5 Sonnet, Claude 3.7 Sonnet, Claude Sonnet 4, Claude Opus 4, Claude 3 Opus, Claude 3 Haiku | Anthropic API |
| Google | Gemini 1.5 Pro, Gemini 1.5 Flash, Gemini 2.5 Pro, Gemini 2.5 Flash | Google AI API |
| DeepSeek | DeepSeek-V3, DeepSeek-V3.1, DeepSeek-R1 | OpenAI 兼容 |
| 阿里云 | 通义千问 Max, Plus, Turbo | OpenAI 兼容 |
| 智谱 AI | GLM-4, GLM-4-Flash | OpenAI 兼容 |
| Moonshot | moonshot-v1-128k, moonshot-v1-32k | OpenAI 兼容 |
| 百川 | Baichuan4, Baichuan3-Turbo | OpenAI 兼容 |
| MiniMax | abab6.5s, abab5.5 | OpenAI 兼容 |
| Ollama | Llama3, Qwen2, Mistral 等 | OpenAI 兼容 (本地) |

> 说明：`Claude Code` 更偏向编程代理/产品能力，不一定对应单一的 API `model` 标识，因此没有作为默认模型种子直接写入；如果你的上游服务提供了明确的模型名，仍然可以在管理台手动新增。

---

## 🔑 管理后台

| 功能 | 说明 |
|------|------|
| **仪表盘** | 实时请求量、延迟、错误率、今日用量概览 |
| **模型管理** | 添加/编辑/删除模型，配置 API Key 和价格 |
| **API Key** | 创建/吊销 Key，设置权限和配额 |
| **路由配置** | 配置路由规则、Fallback 策略 |
| **用量统计** | 按模型/用户/时间维度统计用量和成本 |
| **审计日志** | 全量请求日志查询和筛选 |

默认管理员账号：`admin@aigateway.com` / `admin123`

---

## ⚙️ 配置

环境变量配置（`.env`）：

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DATABASE_URL` | 数据库连接 | `sqlite+aiosqlite:///./ai_gateway.db` |
| `ENCRYPTION_KEY` | 加密密钥 | 需修改 |
| `ADMIN_EMAIL` | 管理员邮箱 | `admin@aigateway.com` |
| `ADMIN_PASSWORD` | 管理员密码 | `admin123` |
| `DEFAULT_RATE_LIMIT` | 默认限流 | `100/min` |
| `DEFAULT_QUOTA` | 默认配额 | `1000000/month` |

---

## 📄 License

MIT
