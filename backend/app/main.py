"""Application factory: wires the API, the rate service and the built frontend together."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.api.routes import router
from app.core.config import Settings, get_settings
from app.providers.registry import PROVIDERS
from app.services.rates import RateService

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def create_app(settings: Settings | None = None, rate_service: RateService | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.rate_service = rate_service or RateService(
            PROVIDERS,
            ttl_seconds=settings.cache_ttl_seconds,
            timeout_seconds=settings.http_timeout_seconds,
            user_agent=settings.user_agent,
        )
        yield
        await app.state.rate_service.aclose()

    app = FastAPI(title="TRON2TOMAN", version=__version__, lifespan=lifespan)
    app.include_router(router)
    _mount_frontend(app, settings)
    return app


def _mount_frontend(app: FastAPI, settings: Settings) -> None:
    dist = settings.frontend_dist
    index = dist / "index.html"
    if not index.exists():

        @app.get("/", include_in_schema=False)
        async def frontend_missing() -> HTMLResponse:
            return HTMLResponse(
                "<h2>Frontend not built yet.</h2><p>Run <code>./run.sh</code> from the project root.</p>",
                status_code=503,
            )

        return

    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    async def spa(path: str) -> FileResponse:
        if path.startswith("api/"):
            raise HTTPException(404, "Not found")
        candidate = (dist / path).resolve()
        if path and candidate.is_file() and dist.resolve() in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(index)


app = create_app()
