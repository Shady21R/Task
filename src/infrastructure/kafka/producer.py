from faststream.kafka import KafkaBroker
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from circuitbreaker import circuit
from core.config import settings
from core.logger import get_logger
from schemas.tasks import Task
from services.metrics import metrics_service

logger = get_logger(__name__)


class KafkaProducerService:
    def __init__(self, broker: KafkaBroker):
        self.broker = broker

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type(Exception)
    )
    @circuit(failure_threshold=5, recovery_timeout=30)
    async def publish_task_created(self, task: Task):
        try:
            await self.broker.publish(
                message=task.model_dump_json(),
                topic=f"{settings.KAFKA_TOPIC}_created",
                key=str(task.id).encode()
            )
            metrics_service.record_kafka_message(f"{settings.KAFKA_TOPIC}_created", True)
            logger.info(f"Successfully published task creation event for task {task.id}")
        except Exception as e:
            metrics_service.record_kafka_message(f"{settings.KAFKA_TOPIC}_created", False)
            logger.error(f"Failed to publish task creation event for task {task.id}: {e}")
            raise

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type(Exception)
    )
    @circuit(failure_threshold=5, recovery_timeout=30)
    async def publish_task_updated(self, task: Task):
        try:
            await self.broker.publish(
                message=task.model_dump_json(),
                topic=f"{settings.KAFKA_TOPIC}_updated",
                key=str(task.id).encode()
            )
            metrics_service.record_kafka_message(f"{settings.KAFKA_TOPIC}_updated", True)
            logger.info(f"Successfully published task update event for task {task.id}")
        except Exception as e:
            metrics_service.record_kafka_message(f"{settings.KAFKA_TOPIC}_updated", False)
            logger.error(f"Failed to publish task update event for task {task.id}: {e}")
            raise

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type(Exception)
    )
    @circuit(failure_threshold=5, recovery_timeout=30)
    async def publish_task_deleted(self, task_id: int):
        try:
            await self.broker.publish(
                message=str(task_id),
                topic=f"{settings.KAFKA_TOPIC}_deleted",
                key=str(task_id).encode()
            )
            metrics_service.record_kafka_message(f"{settings.KAFKA_TOPIC}_deleted", True)
            logger.info(f"Successfully published task deletion event for task {task_id}")
        except Exception as e:
            metrics_service.record_kafka_message(f"{settings.KAFKA_TOPIC}_deleted", False)
            logger.error(f"Failed to publish task deletion event for task {task_id}: {e}")
            raise