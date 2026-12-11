import logging
import time
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.requests import Request

from app.core.config import settings

# Disable default uvicorn access logs in favor of custom structured timing logs
uvicorn_access_logger = logging.getLogger("uvicorn.access")
uvicorn_access_logger.disabled = True

access_logger = logging.getLogger("app.access")


def register_middleware(app: FastAPI) -> None:
    """Register custom request-timing logging, CORS, and TrustedHost middleware."""

    @app.middleware("http")
    async def custom_logging(request: Request, call_next):
        start_time = time.perf_counter()
        response = await call_next(request)
        processing_time = time.perf_counter() - start_time

        client_host = request.client.host if request.client else "unknown"
        client_port = request.client.port if request.client else "-"
        message = (
            f"{client_host}:{client_port} - {request.method} - {request.url.path} "
            f"- {response.status_code} completed after {processing_time:.4f}s"
        )
        access_logger.info(message)
        print(message)
        return response

    allowed_origins = settings.cors_origins_list
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_methods=["*"],
        allow_headers=["*"],
        allow_credentials=bool(allowed_origins),
    )

    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.trusted_hosts_list or ["*"],
    )
