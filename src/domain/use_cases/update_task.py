from core.logger import get_logger
from infrastructure.postgres.database import PostgresDatabase
from infrastructure.postgres.repositories import TaskRepository
from schemas.tasks import Task, UpdateTask
from infrastructure.kafka.producer import KafkaProducerService
from core.exceptions.tasks import DatabaseError, KafkaConnectionError, TaskNotFoundError
from services.cache import cache
from core.config import settings

logger = get_logger(__name__)


class UpdateTaskUseCase:
    def __init__(self, db: PostgresDatabase, repo: TaskRepository, kafka: KafkaProducerService):
        self.db = db
        self.repo = repo
        self.kafka = kafka

    async def execute(self, task_id: int, task: UpdateTask) -> Task:
        try:
            async with self.db.session() as session:
                try:
                    updated_task = await self.repo.update(session, task_id, task)
                except ValueError:
                    raise TaskNotFoundError(task_id)
                
                # Инвалидируем кеш списка задач
                if settings.CACHE_ENABLED:
                    await cache.invalidate_pattern("tasks:list:*")
                
                try:
                    await self.kafka.publish_task_updated(updated_task)
                except Exception as kafka_error:
                    logger.error(f"Failed to publish task update event: {str(kafka_error)}")
                    raise KafkaConnectionError(f"Failed to publish event: {str(kafka_error)}")
                
                return updated_task
        except (TaskNotFoundError, KafkaConnectionError):
            raise  # re-raise specific errors
        except Exception as e:
            logger.exception(f"Database error in UpdateTaskUseCase: {str(e)}")
            raise DatabaseError(f"Failed to update task {task_id}: {str(e)}")