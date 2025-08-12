from dishka import FromDishka
from dishka.integrations.fastapi import inject
from fastapi import APIRouter, HTTPException
from starlette import status
from starlette.responses import Response

from core.exceptions.health_check import HealthCheckError
from schemas.health_check import HealthCheckResult
from services.health_check import HealthCheckService

health_check_router = APIRouter()


@health_check_router.get(
    "/liveness_probe",
    response_class=Response,
    summary="Проверка жизнеспособности",
    description="Простая проверка того, что сервис запущен"
)
async def liveness_probe() -> Response:
    return Response(status_code=status.HTTP_200_OK)


@health_check_router.get(
    "/healthcheck",
    status_code=status.HTTP_200_OK,
    response_model=HealthCheckResult,
    summary="Полная проверка здоровья",
    description="Проверяет состояние всех зависимостей сервиса"
)
@inject
async def healthcheck(healthcheck_service: FromDishka[HealthCheckService]) -> HealthCheckResult:
    return await healthcheck_service.return_status()


@health_check_router.get(
    "/readiness_probe",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Проверка готовности",
    description="Проверяет готовность сервиса к обработке запросов"
)
@inject
async def readiness_probe(healthcheck_service: FromDishka[HealthCheckService]) -> None:
    try:
        await healthcheck_service.return_readiness()
    except HealthCheckError:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
