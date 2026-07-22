from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.videos import router as video_router
from app.core.config import settings
from app.db import create_connection
from app.providers.llm.factory import build_llm_provider
from app.providers.media.factory import build_media_tool
from app.providers.tts.factory import build_narration_tool
from app.rendering.factory import build_renderer
from app.repositories.sqlite import SQLiteProjectRepository
from app.services.video_service import VideoService
from app.tools.script_tool import ScriptTool
from app.tools.subtitle_tool import SubtitleTool


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Compose the object graph once, at startup.

    This is the app's Composition Root: the only place that knows which concrete
    repository, LLM provider, and media provider back the service. Everything
    downstream depends on interfaces, so vendor and storage choices are config,
    not code changes. The shared httpx client is owned here and closed on shutdown.
    """
    connection = create_connection(settings.DATABASE_PATH)
    http_client = httpx.AsyncClient(
        timeout=30.0,
        # Wikimedia (and others) enforce a descriptive User-Agent on downloads too,
        # not just API calls — without it upload.wikimedia.org returns 403.
        headers={"User-Agent": "MiniMontage/0.1 (educational; https://github.com/)"},
        follow_redirects=True,
    )

    repository = SQLiteProjectRepository(connection)
    script_tool = ScriptTool(build_llm_provider(settings))
    media_tool = build_media_tool(settings, http_client)
    narration_tool = build_narration_tool(settings)
    subtitle_tool = SubtitleTool(settings.STORAGE_DIR)
    renderer = build_renderer(settings)
    app.state.video_service = VideoService(
        repository,
        script_tool,
        media_tool,
        narration_tool,
        subtitle_tool,
        renderer,
        settings.STORAGE_DIR,
    )

    try:
        yield
    finally:
        await http_client.aclose()
        connection.close()


app = FastAPI(
    title=settings.APP_NAME,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    video_router,
    prefix=settings.API_PREFIX,
)


@app.get("/health")
async def health():
    """Liveness probe — lets the frontend show whether the backend is reachable."""
    return {
        "status": "ok",
        "llm_provider": settings.LLM_PROVIDER,
        "media_provider": settings.MEDIA_PROVIDER,
        "tts_provider": settings.TTS_PROVIDER,
        "renderer": settings.RENDERER,
    }
