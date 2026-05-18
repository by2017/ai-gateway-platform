"""AI Gateway 主应用"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.api.proxy import proxy_router
from app.api.admin import admin_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时初始化数据库
    await init_db()
    # 初始化默认模型配置
    await _seed_default_models()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI 中转站 — 统一多模型聚合调度平台",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 路由
app.include_router(proxy_router)
app.include_router(admin_router)


@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "ok"}


async def _seed_default_models():
    """初始化默认模型配置"""
    from sqlalchemy import select
    from app.database import async_session
    from app.models import Model

    async with async_session() as db:
        existing_models_result = await db.execute(select(Model.name))
        existing_names = set(existing_models_result.scalars().all())

        defaults = [
            # OpenAI
            Model(name="gpt-4o", display_name="GPT-4o", provider="OpenAI", api_type="openai",
                  api_endpoint="https://api.openai.com", capabilities=["chat", "vision"],
                  price_input=2.5, price_output=10.0),
            Model(name="gpt-4o-mini", display_name="GPT-4o Mini", provider="OpenAI", api_type="openai",
                  api_endpoint="https://api.openai.com", capabilities=["chat", "vision"],
                  price_input=0.15, price_output=0.6),
            Model(name="gpt-4-turbo", display_name="GPT-4 Turbo", provider="OpenAI", api_type="openai",
                  api_endpoint="https://api.openai.com", capabilities=["chat", "vision"],
                  price_input=10.0, price_output=30.0),
            # // AIGC START
            Model(name="gpt-5.5", display_name="GPT-5.5", provider="OpenAI", api_type="openai",
                  api_endpoint="https://api.openai.com", capabilities=["chat", "vision", "completion"],
                  price_input=8.0, price_output=24.0),
            Model(name="gpt-5.5-mini", display_name="GPT-5.5 Mini", provider="OpenAI", api_type="openai",
                  api_endpoint="https://api.openai.com", capabilities=["chat", "completion"],
                  price_input=1.0, price_output=4.0),
            Model(name="o1", display_name="OpenAI o1", provider="OpenAI", api_type="openai",
                  api_endpoint="https://api.openai.com", capabilities=["chat", "reasoning"],
                  price_input=15.0, price_output=60.0),
            Model(name="o3", display_name="OpenAI o3", provider="OpenAI", api_type="openai",
                  api_endpoint="https://api.openai.com", capabilities=["chat", "reasoning"],
                  price_input=10.0, price_output=40.0),
            Model(name="o4-mini", display_name="OpenAI o4-mini", provider="OpenAI", api_type="openai",
                  api_endpoint="https://api.openai.com", capabilities=["chat", "reasoning"],
                  price_input=1.1, price_output=4.4),
            # // AIGC END
            # Anthropic
            Model(name="claude-3-5-sonnet", display_name="Claude 3.5 Sonnet", provider="Anthropic", api_type="anthropic",
                  api_endpoint="https://api.anthropic.com", capabilities=["chat", "vision"],
                  price_input=3.0, price_output=15.0),
            Model(name="claude-3-opus", display_name="Claude 3 Opus", provider="Anthropic", api_type="anthropic",
                  api_endpoint="https://api.anthropic.com", capabilities=["chat", "vision"],
                  price_input=15.0, price_output=75.0),
            Model(name="claude-3-haiku", display_name="Claude 3 Haiku", provider="Anthropic", api_type="anthropic",
                  api_endpoint="https://api.anthropic.com", capabilities=["chat"],
                  price_input=0.25, price_output=1.25),
            # // AIGC START
            Model(name="claude-3-7-sonnet", display_name="Claude 3.7 Sonnet", provider="Anthropic", api_type="anthropic",
                  api_endpoint="https://api.anthropic.com", capabilities=["chat", "vision", "completion"],
                  price_input=3.5, price_output=17.5),
            Model(name="claude-sonnet-4", display_name="Claude Sonnet 4", provider="Anthropic", api_type="anthropic",
                  api_endpoint="https://api.anthropic.com", capabilities=["chat", "vision", "completion"],
                  price_input=4.0, price_output=20.0),
            Model(name="claude-opus-4", display_name="Claude Opus 4", provider="Anthropic", api_type="anthropic",
                  api_endpoint="https://api.anthropic.com", capabilities=["chat", "vision", "completion"],
                  price_input=18.0, price_output=90.0),
            # // AIGC END
            # Google
            Model(name="gemini-1.5-pro", display_name="Gemini 1.5 Pro", provider="Google", api_type="google",
                  api_endpoint="https://generativelanguage.googleapis.com", capabilities=["chat", "vision"],
                  price_input=1.25, price_output=5.0),
            Model(name="gemini-1.5-flash", display_name="Gemini 1.5 Flash", provider="Google", api_type="google",
                  api_endpoint="https://generativelanguage.googleapis.com", capabilities=["chat"],
                  price_input=0.075, price_output=0.3),
            # // AIGC START
            Model(name="gemini-2.5-pro", display_name="Gemini 2.5 Pro", provider="Google", api_type="google",
                  api_endpoint="https://generativelanguage.googleapis.com", capabilities=["chat", "vision", "completion"],
                  price_input=1.5, price_output=6.0),
            Model(name="gemini-2.5-flash", display_name="Gemini 2.5 Flash", provider="Google", api_type="google",
                  api_endpoint="https://generativelanguage.googleapis.com", capabilities=["chat", "vision"],
                  price_input=0.1, price_output=0.4),
            # // AIGC END
            # DeepSeek
            Model(name="deepseek-v3", display_name="DeepSeek V3", provider="DeepSeek", api_type="deepseek",
                  api_endpoint="https://api.deepseek.com", capabilities=["chat"],
                  price_input=0.27, price_output=1.1),
            Model(name="deepseek-r1", display_name="DeepSeek R1", provider="DeepSeek", api_type="deepseek",
                  api_endpoint="https://api.deepseek.com", capabilities=["chat"],
                  price_input=0.55, price_output=2.19),
            # // AIGC START
            Model(name="deepseek-v3.1", display_name="DeepSeek V3.1", provider="DeepSeek", api_type="deepseek",
                  api_endpoint="https://api.deepseek.com", capabilities=["chat", "completion"],
                  price_input=0.3, price_output=1.2),
            # // AIGC END
            # 通义千问
            Model(name="qwen-max", display_name="通义千问 Max", provider="阿里云", api_type="qwen",
                  api_endpoint="https://dashscope.aliyuncs.com", capabilities=["chat"],
                  price_input=0.4, price_output=1.2),
            Model(name="qwen-plus", display_name="通义千问 Plus", provider="阿里云", api_type="qwen",
                  api_endpoint="https://dashscope.aliyuncs.com", capabilities=["chat"],
                  price_input=0.08, price_output=0.2),
            # // AIGC START
            Model(name="qwen-turbo", display_name="通义千问 Turbo", provider="阿里云", api_type="qwen",
                  api_endpoint="https://dashscope.aliyuncs.com", capabilities=["chat", "completion"],
                  price_input=0.03, price_output=0.06),
            # // AIGC END
            # 智谱
            Model(name="glm-4", display_name="GLM-4", provider="智谱AI", api_type="zhipu",
                  api_endpoint="https://open.bigmodel.cn", capabilities=["chat"],
                  price_input=0.1, price_output=0.1),
            # // AIGC START
            Model(name="glm-4-flash", display_name="GLM-4-Flash", provider="智谱AI", api_type="zhipu",
                  api_endpoint="https://open.bigmodel.cn", capabilities=["chat", "completion"],
                  price_input=0.03, price_output=0.03),
            # // AIGC END
            # Moonshot
            Model(name="moonshot-v1-128k", display_name="Moonshot V1 128K", provider="Moonshot", api_type="moonshot",
                  api_endpoint="https://api.moonshot.cn", capabilities=["chat"],
                  price_input=0.6, price_output=0.6),
            # // AIGC START
            Model(name="moonshot-v1-32k", display_name="Moonshot V1 32K", provider="Moonshot", api_type="moonshot",
                  api_endpoint="https://api.moonshot.cn", capabilities=["chat", "completion"],
                  price_input=0.3, price_output=0.3),
            # // AIGC END
            # 百川
            Model(name="baichuan4", display_name="百川4", provider="百川", api_type="baichuan",
                  api_endpoint="https://api.baichuan-ai.com", capabilities=["chat"],
                  price_input=0.1, price_output=0.1),
            # // AIGC START
            Model(name="baichuan3-turbo", display_name="百川3 Turbo", provider="百川", api_type="baichuan",
                  api_endpoint="https://api.baichuan-ai.com", capabilities=["chat", "completion"],
                  price_input=0.05, price_output=0.05),
            # // AIGC END
            # MiniMax
            Model(name="abab6.5s", display_name="Abab 6.5s", provider="MiniMax", api_type="minimax",
                  api_endpoint="https://api.minimax.chat", capabilities=["chat"],
                  price_input=0.05, price_output=0.05),
            # // AIGC START
            Model(name="abab5.5", display_name="Abab 5.5", provider="MiniMax", api_type="minimax",
                  api_endpoint="https://api.minimax.chat", capabilities=["chat", "completion"],
                  price_input=0.03, price_output=0.03),
            # // AIGC END
            # Embeddings
            Model(name="text-embedding-3-small", display_name="Text Embedding 3 Small", provider="OpenAI", api_type="openai",
                  api_endpoint="https://api.openai.com", capabilities=["embedding"],
                  price_input=0.02, price_output=0.0),
            # Images
            Model(name="gpt-image-1", display_name="GPT Image 1", provider="OpenAI", api_type="openai",
                  api_endpoint="https://api.openai.com", capabilities=["image"],
                  price_input=0.0, price_output=0.0),
        ]

        # // AIGC START
        missing_models = [model for model in defaults if model.name not in existing_names]
        if missing_models:
            db.add_all(missing_models)
            await db.commit()
        # // AIGC END
