import logging
import time
import uuid

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from redis import RedisError
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.deps import DbSession, RedisClient
from app.errors import DomainError
from app.routers import auth, authors, books, categories, inventory, reports, sales, users

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("bookstore")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="Catalog, inventory, sales and reports for a bookstore.",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
        swagger_ui_oauth2_redirect_url="/api/docs/oauth2-redirect",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - started) * 1000
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "%s %s -> %s in %.1f ms [%s]",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
            request_id,
        )
        return response

    @app.exception_handler(DomainError)
    async def handle_domain_error(_request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code, content={"detail": exc.detail}, headers=exc.headers
        )

    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(_request: Request, exc: IntegrityError) -> JSONResponse:
        logger.warning("Integrity error: %s", exc.orig)
        return JSONResponse(
            status_code=409,
            content={"detail": "The data conflicts with existing records. Please retry."},
        )

    api = APIRouter(prefix="/api")

    @api.get("/health", tags=["meta"])
    def health(db: DbSession, redis: RedisClient) -> dict[str, str]:
        db.execute(text("SELECT 1"))
        try:
            redis_status = "ok" if redis.ping() else "unavailable"
        except RedisError:
            redis_status = "unavailable"
        return {"status": "ok", "database": "ok", "redis": redis_status}

    for module in (auth, users, authors, categories, books, inventory, sales, reports):
        api.include_router(module.router)
    app.include_router(api)
    return app


app = create_app()
