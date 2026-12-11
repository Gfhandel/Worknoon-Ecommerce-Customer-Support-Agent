from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.core.config import settings
from app.core.database import engine
from app.core.exceptions import register_exception_handlers
from app.core.middleware import register_middleware
from app.core.observability import configure_logfire
from app.modules.auth.router import router as auth_router
from app.modules.products.router import router as products_router
from app.modules.orders.router import router as orders_router
from app.modules.refunds.router import router as refunds_router
from app.modules.knowledge_base.router import router as kb_router
from app.modules.support.router import router as support_router
from app.modules.threads.router import router as threads_router
from app.modules.copilot.router import router as copilot_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    print(f"{settings.PROJECT_NAME} backend started.")
    yield
    print("Shutting down backend.")


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="E-Commerce Customer Support AI Copilot - Feature-First Modular Backend",
    version="0.1.0",
    lifespan=lifespan,
)

register_exception_handlers(app)
register_middleware(app)
configure_logfire(app=app, engine=engine)

app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
app.include_router(products_router, prefix=settings.API_V1_PREFIX)
app.include_router(orders_router, prefix=settings.API_V1_PREFIX)
app.include_router(refunds_router, prefix=settings.API_V1_PREFIX)
app.include_router(kb_router, prefix=settings.API_V1_PREFIX)
app.include_router(support_router, prefix=settings.API_V1_PREFIX)
app.include_router(threads_router, prefix=settings.API_V1_PREFIX)
app.include_router(copilot_router, prefix=settings.API_V1_PREFIX)


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "dry_run_mode": settings.is_dry_run,
        "primary_model": settings.PRIMARY_MODEL,
        "has_gemini": settings.has_gemini,
        "has_groq": settings.has_groq,
    }


@app.get("/")
async def root():
    return {
        "message": f"Welcome to {settings.PROJECT_NAME} API. Visit /docs for OpenAPI documentation.",
        "health": "/health",
        "docs": "/docs",
    }
