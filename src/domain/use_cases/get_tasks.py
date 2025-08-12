from core.logger import get_logger
from infrastructure.postgres.database import PostgresDatabase
from infrastructure.postgres.repositories import TaskRepository
from schemas.tasks import Task
from core.exceptions.tasks import DatabaseError
from services.cache import cache
from services.metrics import metrics_service
from core.config import settings
from core.tracing import add_span_attributes, add_span_event

logger = get_logger(__name__)


class GetTasksUseCase:
    def __init__(self, db: PostgresDatabase, repo: TaskRepository):
        self.db = db
        self.repo = repo

    async def execute(self, limit: int = 100, offset: int = 0) -> tuple[list[Task], int]:
        # Добавляем атрибуты к span для трассировки
        add_span_attributes({
            "operation": "get_tasks",
            "limit": limit,
            "offset": offset
        })
        
        # Генерируем ключ для кеширования
        cache_key = f"tasks:list:{limit}:{offset}" if settings.CACHE_ENABLED else None
        
        # Пытаемся получить из кеша
        if cache_key:
            cached_result = await cache.get(cache_key)
            if cached_result:
                add_span_event("cache_hit", {"key": cache_key})
                logger.info(f"Cache hit for key: {cache_key}")
                tasks_data = [Task(**task_data) for task_data in cached_result["tasks"]]
                return tasks_data, cached_result["total"]
        
        try:
            add_span_event("database_query_start")
            async with self.db.session() as session:
                tasks = await self.repo.get_all(session, limit=limit, offset=offset)
                total_count = await self.repo.count_all(session)
                
                # Записываем метрики
                metrics_service.record_task_operation("list")
                
                # Кешируем результат
                if cache_key:
                    cache_data = {
                        "tasks": [task.model_dump() for task in tasks],
                        "total": total_count
                    }
                    await cache.set(cache_key, cache_data, settings.CACHE_TTL)
                    add_span_event("cache_set", {"key": cache_key})
                
                add_span_event("database_query_success", {"total_count": total_count})
                return tasks, total_count
                
        except Exception as e:
            add_span_event("database_query_error", {"error": str(e)})
            logger.exception(f"Database error in GetTasksUseCase: {str(e)}")
            raise DatabaseError(f"Failed to retrieve tasks: {str(e)}")