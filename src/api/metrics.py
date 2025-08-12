from fastapi import APIRouter
from starlette.responses import Response

from services.metrics import metrics_service

metrics_router = APIRouter()


@metrics_router.get(
    "/metrics",
    response_class=Response,
    summary="Prometheus метрики",
    description="Endpoint для сбора метрик Prometheus"
)
async def get_metrics() -> Response:
    metrics_data = metrics_service.get_metrics()
    return Response(
        content=metrics_data,
        media_type="text/plain; version=0.0.4; charset=utf-8"
    )
