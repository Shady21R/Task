from core.logger import get_logger
from infrastructure.postgres.database import PostgresDatabase
from infrastructure.postgres.repositories import TaskRepository
from infrastructure.kafka.producer import KafkaProducerService
from core.exceptions.tasks import DatabaseError, KafkaConnectionError, TaskNotFoundError
from services.cache import cache
from core.config import settings

logger = get_logger(__name__)


class DeleteTaskUseCase:
    def __init__(self, db: PostgresDatabase, repo: TaskRepository, kafka: KafkaProducerService):
        self.db = db
        self.repo = repo
        self.kafka = kafka

    async def execute(self, task_id: int) -> None:
        try:
            async with self.db.session() as session:
                try:
                    await self.repo.delete(session, task_id)
                except ValueError:
                    raise TaskNotFoundError(task_id)
                
                # Инвалидируем кеш списка задач
                if settings.CACHE_ENABLED:
                    await cache.invalidate_pattern("tasks:list:*")
                
                try:
                    await self.kafka.publish_task_deleted(task_id)
                except Exception as kafka_error:
                    logger.error(f"Failed to publish task deletion event: {str(kafka_error)}")
                    raise KafkaConnectionError(f"Failed to publish event: {str(kafka_error)}")
        except (TaskNotFoundError, KafkaConnectionError):
            raise  # re-raise specific errors
        except Exception as e:
            logger.exception(f"Database error in DeleteTaskUseCase: {str(e)}")
            raise DatabaseError(f"Failed to delete task {task_id}: {str(e)}")