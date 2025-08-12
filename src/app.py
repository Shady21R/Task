from contextlib import asynccontextmanager
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from dishka.integrations.fastapi import setup_dishka

from api.tasks import tasks_router
from api.health_check import health_check_router
from api.metrics import metrics_router
from core.config import settings
from core.logger import get_logger
from core.middleware import PrometheusMiddleware
from core.tracing import setup_tracing
from domain.providers.setup import container

logger = get_logger(__name__)

def create_app() -> FastAPI:
    app = FastAPI(title="Task Service", root_path=settings.ROOT_PATH)
    
    # Настройка трассировки
    setup_tracing(app, "task-service")
    
    # Добавляем middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Prometheus middleware (только если включены метрики)
    if settings.METRICS_ENABLED:
        app.add_middleware(PrometheusMiddleware)
    
    # Добавляем роутеры
    app.include_router(tasks_router, tags=["Tasks"])
    app.include_router(health_check_router, tags=["Health Check"])
    app.include_router(metrics_router, tags=["Metrics"])
    
    setup_dishka(container, app)
    return app