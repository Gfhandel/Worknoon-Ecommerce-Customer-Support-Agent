from typing import Optional
import logfire
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.config import settings

_configured = False


def configure_logfire(
    app: Optional[FastAPI] = None,
    engine: Optional[AsyncEngine] = None,
    instrument_celery: bool = False,
    service_name: str = "ecommerce-copilot-api",
) -> None:
    """Configure Pydantic Logfire and instrument FastAPI, Pydantic AI, SQLAlchemy, and Celery."""
    global _configured
    if not _configured:
        token = settings.LOGFIRE_TOKEN.strip() or None
        logfire.configure(
            token=token,
            service_name=service_name,
            send_to_logfire="if-token-present",
            console=False,
        )
        logfire.instrument_pydantic_ai()
        _configured = True

    if app is not None:
        logfire.instrument_fastapi(app, excluded_urls=["/health", "/"])

    if engine is not None:
        logfire.instrument_sqlalchemy(engine=engine.sync_engine, skip_dep_check=True)

    if instrument_celery:
        logfire.instrument_celery()
