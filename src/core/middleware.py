import time
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from services.metrics import metrics_service


class PrometheusMiddleware(BaseHTTPMiddleware):
    """Middleware для автоматического сбора HTTP метрик"""
    
    def __init__(self, app, skip_paths: list[str] = None):
        super().__init__(app)
        self.skip_paths = skip_paths or ["/metrics", "/docs", "/redoc", "/openapi.json"]

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Пропускаем служебные endpoints
        if request.url.path in self.skip_paths:
            return await call_next(request)
        
        start_time = time.time()
        
        # Выполняем запрос
        response = await call_next(request)
        
        # Вычисляем время выполнения
        duration = time.time() - start_time
        
        # Записываем метрики
        metrics_service.record_http_request(
            method=request.method,
            endpoint=self._normalize_endpoint(request.url.path),
            status_code=response.status_code,
            duration=duration
        )
        
        return response
    
    def _normalize_endpoint(self, path: str) -> str:
        """Нормализует path для метрик (заменяет ID на шаблоны)"""
        parts = path.split("/")
        normalized_parts = []
        
        for part in parts:
            if part.isdigit():
                normalized_parts.append("{id}")
            else:
                normalized_parts.append(part)
        
        return "/".join(normalized_parts)
