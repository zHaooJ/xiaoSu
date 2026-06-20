import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from xiaosu_api.config import get_settings
from xiaosu_api.routing import include_router_eager
from xiaosu_api.routes.admin import router as admin_router
from xiaosu_api.routes.agent import router as agent_router
from xiaosu_api.routes.chat import router as chat_router
from xiaosu_api.routes.documents import router as documents_router
from xiaosu_api.routes.im import router as im_router
from xiaosu_api.routes.mock_api import router as mock_api_router


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()
    logging.getLogger("xiaosu_api").info("api_started service=%s", settings.app_name)
    app = FastAPI(title="Xiaosu API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_parse_cors_origins(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    include_router_eager(app, mock_api_router)
    include_router_eager(app, documents_router)
    include_router_eager(app, chat_router)
    include_router_eager(app, agent_router)
    include_router_eager(app, im_router)
    include_router_eager(app, admin_router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {
            "status": "ok",
            "service": settings.app_name,
            "im_provider": settings.im_provider,
        }

    return app


def _parse_cors_origins(value: str) -> list[str]:
    return [origin.strip() for origin in value.split(",") if origin.strip()]


def configure_logging() -> None:
    settings = get_settings()
    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    log_dir = Path(settings.log_dir)
    if not log_dir.is_absolute():
        log_dir = Path(__file__).resolve().parents[4] / log_dir
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = str((log_dir / "api.log").resolve())

    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    if any(
        isinstance(handler, RotatingFileHandler) and str(getattr(handler, "baseFilename", "")) == log_file
        for handler in root_logger.handlers
    ):
        return

    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    file_handler = RotatingFileHandler(
        log_dir / "api.log",
        maxBytes=2 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)
    root_logger.addHandler(file_handler)


app = create_app()
