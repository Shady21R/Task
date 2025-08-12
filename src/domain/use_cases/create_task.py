from core.logger import get_logger
from infrastructure.postgres.database import PostgresDatabase
from infrastructure.postgres.repositories import TaskRepository
from schemas.tasks import Task, CreateTask
from infrastructure.kafka.producer import KafkaProducerService
from core.exceptions.tasks import DatabaseError, KafkaConnectionError
from services.metrics import metrics_service
from services.cache import cache
from core.config import settings
from core.tracing import add_span_attributes, add_span_event

logger = get_logger(__name__)


class CreateTaskUseCase:
    def __init__(self, db: PostgresDatabase, repo: TaskRepository, kafka: KafkaProducerService):
        self.db = db
        self.repo = repo
        self.kafka = kafka

    async def execute(self, task: CreateTask) -> Task:
        # Добавляем атрибуты к span
        add_span_attributes({
            "operation": "create_task",
            "task.title": task.title,
            "task.description": task.description or "None"
        })
        
        try:
            add_span_event("database_create_start")
            async with self.db.session() as session:
                created_task = await self.repo.create(session, task)
                
                # Записываем метрики
                metrics_service.record_task_operation("created")
                
                # Инвалидируем кеш списка задач
                if settings.CACHE_ENABLED:
                    await cache.invalidate_pattern("tasks:list:*")
                
                add_span_event("database_create_success", {"task_id": created_task.id})
                
                try:
                    add_span_event("kafka_publish_start")
                    await self.kafka.publish_task_created(created_task)
                    add_span_event("kafka_publish_success")
                except Exception as kafka_error:
                    add_span_event("kafka_publish_error", {"error": str(kafka_error)})
                    logger.error(f"Failed to publish task creation event: {str(kafka_error)}")
                    raise KafkaConnectionError(f"Failed to publish event: {str(kafka_error)}")
                
                return created_task
                
        except KafkaConnectionError:
            raise  # re-raise Kafka errors
        except Exception as e:
            add_span_event("database_create_error", {"error": str(e)})
            logger.exception(f"Database error in CreateTaskUseCase: {str(e)}")
            raise DatabaseError(f"Failed to create task: {str(e)}")
