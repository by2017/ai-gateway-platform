# AI 中转站（AI Gateway）产品需求文档

> 版本：v2.0 | 日期：2026-05-13 | 作者：AI 产品团队

---

## 1. 产品概述

### 1.1 产品定位

**AI 中转站**（AI Gateway）是一个**多模型聚合调度平台**，作为"中间层枢纽"集成国内外主流大模型，提供统一 API 接口、智能路由、成本管控、安全合规的一站式服务。

核心定位：**多模型聚合枢纽 + 统一调度中枢 + 成本优化工具**，解决用户"多模型切换繁琐、接口不兼容、成本难控制、能力单一"的核心痛点。

### 1.2 核心价值

| 价值维度 | 描述 |
|----------|------|
| **统一接入** | 一套 OpenAI 兼容 API，对接 OpenAI、Claude、Gemini、通义千问、文心一言、DeepSeek、智谱 GLM、Moonshot、百川、MiniMax、讯飞星火、Ollama 本地模型等 20+ 模型 |
| **智能路由** | 根据成本、延迟、质量、可用性自动选择最优模型；支持 Fallback 降级 |
| **成本优化** | 统一计费看板，按模型/用户/团队维度统计用量，自动推荐性价比最优方案 |
| **安全合规** | API Key 统一管理、请求审计日志、敏感词过滤、数据脱敏 |
| **高可用** | 多模型冗余、自动重试、熔断降级、限流保护 |

### 1.3 目标用户

| 角色 | 需求 |
|------|------|
| **个人创作者** | 可视化界面，按需调用不同模型，低成本使用 |
| **企业开发者** | 统一 API/SDK，支持批量调用、模型切换、异常重试 |
| **AI 产品经理** | 监控模型调用质量、成本、延迟，灵活调整路由策略 |
| **运维/SRE** | 监控系统健康状态，配置限流熔断策略 |
| **企业管理者** | 成本管控、用量审计、权限管理 |

---

## 2. 系统架构

### 2.1 架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                        客户端层 (Clients)                        │
│   Web App │ API Client │ SDK │ Postman/curl │ 第三方应用         │
└──────────────────────────┬──────────────────────────────────────┘
                           │ OpenAI 兼容 API
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                     AI 中转站 (AI Gateway)                      │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐   │
│  │ 认证鉴权  │ │ 智能路由  │ │ 限流熔断  │ │ 请求/响应转换     │   │
│  │ Auth     │ │ Router   │ │ RateLimit│ │ Transformer      │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────────┘   │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐   │
│  │ 计费统计  │ │ 审计日志  │ │ 缓存加速  │ │ 敏感词过滤       │   │
│  │ Billing  │ │ AuditLog │ │ Cache    │ │ ContentFilter    │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────────┘   │
└──────────────────────────┬──────────────────────────────────────┘
                           │ 适配器层
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    模型厂商适配层 (Adapters)                      │
│  OpenAI │ Claude │ Gemini │ 通义千问 │ DeepSeek │ 文心一言 │ ... │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 技术选型

| 层级 | 技术 | 理由 |
|------|------|------|
| **后端** | Python 3 + FastAPI | 异步高性能、类型安全、生态丰富、开发效率高 |
| **前端** | React + Ant Design + TypeScript | 企业级 UI、组件丰富、类型安全 |
| **数据库** | SQLite (开发) / PostgreSQL (生产) | 轻量起步、生产可迁移 |
| **缓存** | 内存缓存 (开发) / Redis (生产) | 会话缓存、限流计数 |
| **ORM** | SQLAlchemy 2.0 | Python 最成熟的 ORM，支持异步 |
| **部署** | Docker Compose | 一键部署、环境一致 |

---

## 3. 功能模块设计

### 3.1 统一 API 接口（OpenAI 兼容）

```
POST /v1/chat/completions      # 对话补全（核心）
POST /v1/completions           # 文本补全
POST /v1/embeddings            # 向量嵌入
GET  /v1/models                # 模型列表
POST /v1/images/generations    # 图片生成
```

请求/响应格式与 OpenAI 完全兼容，支持 SSE 流式响应。

### 3.2 模型管理

| 厂商 | 模型 | API 协议 |
|------|------|----------|
| **OpenAI** | GPT-4o, GPT-4o-mini, GPT-4-turbo, o1, o3 | OpenAI API |
| **Anthropic** | Claude 3.5 Sonnet, Claude 3 Opus, Claude 3 Haiku | Anthropic API（需转换） |
| **Google** | Gemini 1.5 Pro, Gemini 1.5 Flash | Google AI API（需转换） |
| **阿里云** | 通义千问 Max, Plus, Turbo | OpenAI 兼容 |
| **百度** | 文心一言 ERNIE-4.0, ERNIE-3.5 | 百度 API（需转换） |
| **DeepSeek** | DeepSeek-V3, DeepSeek-R1 | OpenAI 兼容 |
| **智谱 AI** | GLM-4, GLM-4-Flash | OpenAI 兼容 |
| **Moonshot** | moonshot-v1-128k, moonshot-v1-32k | OpenAI 兼容 |
| **百川** | Baichuan4, Baichuan3-Turbo | OpenAI 兼容 |
| **MiniMax** | abab6.5s, abab5.5 | OpenAI 兼容 |
| **讯飞** | 星火 4.0, 星火 3.5 | 讯飞 API（需转换） |
| **Ollama** | Llama3, Qwen2, Mistral 等 | OpenAI 兼容（本地） |

### 3.3 智能路由

| 策略 | 说明 |
|------|------|
| **轮询** | 按权重轮询分配请求 |
| **最低延迟** | 选择当前延迟最低的模型 |
| **最低成本** | 选择当前单价最低的模型 |
| **Fallback** | 主模型失败时自动切换备用模型 |

### 3.4 认证与安全

- API Key 创建/吊销/轮换
- Key 绑定用户/团队，支持权限范围和调用限额
- 请求审计日志（全量记录）
- 敏感词过滤

### 3.5 计费与用量

- 按 Token 计费（输入/输出 token 数 × 模型单价）
- 实时用量仪表盘
- 按用户/模型/时间维度统计
- 用量预警

### 3.6 可观测性

| 指标 | 说明 |
|------|------|
| 请求量 (QPS) | 每秒请求数 |
| 延迟 | P50/P90/P99 响应时间 |
| 错误率 | 4xx/5xx 错误比例 |
| Token 用量 | 输入/输出 token 总量 |
| 可用性 | 各模型厂商可用率 |

---

## 4. 管理控制台

```
├── 首页仪表盘 (Dashboard) — 实时请求量/延迟/错误率/今日用量
├── 模型管理 (Models) — 模型列表/启用禁用/价格配置
├── API Key 管理 (Keys) — Key 创建/吊销/权限/限额
├── 路由配置 (Routing) — 路由规则/策略配置
├── 用量统计 (Usage) — 用量趋势/成本分析
├── 监控告警 (Monitoring) — 实时监控/告警规则
├── 审计日志 (Audit) — 请求日志/操作日志
└── 系统设置 (Settings) — 系统配置/用户管理
```

---

## 5. 数据模型

```
Model (模型)
├── id, name, display_name, provider
├── api_type, api_endpoint, api_key_encrypted
├── capabilities[], price_input, price_output
├── enabled, created_at, updated_at

APIKey (API 密钥)
├── id, key_hash, key_prefix, name
├── user_id, permissions, rate_limit, quota
├── expires_at, enabled, created_at, last_used_at

Route (路由规则)
├── id, name, match_model, strategy
├── targets[], fallback_targets[]
├── enabled, priority, created_at

RequestLog (请求日志)
├── id, request_id, api_key_id, model, provider
├── status_code, input_tokens, output_tokens
├── latency_ms, cost, created_at

UsageRecord (用量记录)
├── id, user_id, model, input_tokens, output_tokens
├── cost, date, created_at
```

---

## 6. API 接口设计

### 6.1 代理 API（OpenAI 兼容）

```
POST   /v1/chat/completions
POST   /v1/completions
POST   /v1/embeddings
GET    /v1/models
POST   /v1/images/generations
```

### 6.2 管理 API

```
# 模型管理
GET/POST       /api/v1/admin/models
GET/PUT/DELETE /api/v1/admin/models/{id}

# API Key 管理
GET/POST       /api/v1/admin/keys
PUT/DELETE     /api/v1/admin/keys/{id}

# 路由管理
GET/POST       /api/v1/admin/routes
PUT/DELETE     /api/v1/admin/routes/{id}

# 用量统计
GET /api/v1/admin/usage
GET /api/v1/admin/usage/daily
GET /api/v1/admin/usage/by-model

# 监控
GET /api/v1/admin/monitoring/stats
GET /api/v1/admin/monitoring/health

# 审计日志
GET /api/v1/admin/audit-logs
```

---

## 7. 非功能需求

| 指标 | 目标 |
|------|------|
| 代理延迟开销 | < 5ms (P99) |
| 并发连接数 | > 10,000 |
| 流式首 token 延迟 | < 100ms |
| 系统可用性 | > 99.9% |
| API Key 加密 | AES-256 |
| 传输加密 | TLS 1.3 |

---

## 8. 里程碑

| 阶段 | 时间 | 交付物 |
|------|------|--------|
| **M1: MVP** | 2 周 | 核心代理、基础管理界面、5+ 模型接入 |
| **M2: 完善** | 2 周 | 智能路由、计费统计、监控面板 |
| **M3: 企业级** | 2 周 | 安全加固、审计日志、多租户 |
| **M4: 生态** | 持续 | SDK、插件市场、更多模型 |
