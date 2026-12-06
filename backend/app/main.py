from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import provider, router
from app.config import BACKEND_ROOT, env_settings
from app.db.database import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    init_db()
    # Warm up A-share dictionary asynchronously so server startup stays instant
    asyncio.create_task(_warmup_dictionary())
    yield


async def _warmup_dictionary() -> None:
    try:
        cnt = await provider.refresh_dictionary(force=False)
        logger.info("A-share dictionary ready (%d stocks).", cnt)
    except Exception as exc:
        logger.warning("Dictionary warm-up error: %s", exc)


app = FastAPI(
    title="AlphaSight Terminal API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=env_settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

# Serve built frontend bundle when available (production / single-process self-hosting)
FRONTEND_DIST = (BACKEND_ROOT.parent / "frontend" / "dist").resolve()
if FRONTEND_DIST.exists() and (FRONTEND_DIST / "index.html").exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str) -> FileResponse:
        target = (FRONTEND_DIST / full_path).resolve()
        if full_path and target.is_file() and str(target).startswith(str(FRONTEND_DIST)):
            return FileResponse(str(target))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
