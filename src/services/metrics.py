from typing import Dict, Any
import time
from functools import wraps

from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry, generate_latest
from fastapi import Request, Response


class MetricsService:
    def __init__(self):
        # Создаем собственный registry для изоляции метрик
        self.registry = CollectorRegistry()
        
        # HTTP метрики
        self.http_requests_total = Counter(
            'http_requests_total',
            'Total HTTP requests',
            ['method', 'endpoint', 'status'],
            registry=self.registry
        )
        
        self.http_request_duration = Histogram(
            'http_request_duration_seconds',
            'HTTP request duration in seconds',
            ['method', 'endpoint'],
            registry=self.registry
        )
        
        # Task метрики
        self.tasks_total = Counter(
            'tasks_total',
            'Total number of tasks',
            ['operation'],  # created, updated, deleted
            registry=self.registry
        )
        
        self.tasks_by_status = Gauge(
            'tasks_by_status',
            'Number of tasks by status',
            ['status'],
            registry=self.registry
        )
        
        # Database метрики
        self.database_operations_total = Counter(
            'database_operations_total',
            'Total database operations',
            ['operation', 'table'],
            registry=self.registry
        )
        
        self.database_operation_duration = Histogram(
            'database_operation_duration_seconds',
            'Database operation duration in seconds',
            ['operation', 'table'],
            registry=self.registry
        )
        
        # Kafka метрики
        self.kafka_messages_total = Counter(
            'kafka_messages_total',
            'Total Kafka messages sent',
            ['topic', 'status'],  # success, error
            registry=self.registry
        )
        
        # Health check метрики
        self.health_check_status = Gauge(
            'health_check_status',
            'Health check status',
            ['component'],  # postgres, kafka
            registry=self.registry
        )

    def get_metrics(self) -> bytes:
        """Возвращает метрики в формате Prometheus"""
        return generate_latest(self.registry)

    def record_http_request(self, method: str, endpoint: str, status_code: int, duration: float):
        """Записывает HTTP запрос"""
        self.http_requests_total.labels(
            method=method,
            endpoint=endpoint,
            status=str(status_code)
        ).inc()
        
        self.http_request_duration.labels(
            method=method,
            endpoint=endpoint
        ).observe(duration)

    def record_task_operation(self, operation: str):
        """Записывает операцию с задачей"""
        self.tasks_total.labels(operation=operation).inc()

    def set_tasks_by_status(self, status: str, count: int):
        """Устанавливает количество задач по статусу"""
        self.tasks_by_status.labels(status=status).set(count)

    def record_database_operation(self, operation: str, table: str, duration: float):
        """Записывает операцию с базой данных"""
        self.database_operations_total.labels(
            operation=operation,
            table=table
        ).inc()
        
        self.database_operation_duration.labels(
            operation=operation,
            table=table
        ).observe(duration)

    def record_kafka_message(self, topic: str, success: bool):
        """Записывает отправку сообщения в Kafka"""
        status = "success" if success else "error"
        self.kafka_messages_total.labels(
            topic=topic,
            status=status
        ).inc()

    def set_health_status(self, component: str, is_healthy: bool):
        """Устанавливает статус здоровья компонента"""
        self.health_check_status.labels(component=component).set(1 if is_healthy else 0)


# Глобальный экземпляр для использования в приложении
metrics_service = MetricsService()


def track_database_operation(operation: str, table: str):
    """Декоратор для отслеживания операций с БД"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                metrics_service.record_database_operation(operation, table, duration)
                return result
            except Exception as e:
                duration = time.time() - start_time
                metrics_service.record_database_operation(f"{operation}_error", table, duration)
                raise
        return wrapper
    return decorator
