import asyncio
import logging
from functools import cached_property
from typing import Callable

from faststream.kafka import KafkaBroker
from sqlalchemy import text

from core.exceptions.health_check import HealthCheckError
from infrastructure.postgres.database import PostgresDatabase
from schemas.health_check import HealthCheckResult, HealthStatus

logger = logging.getLogger(__name__)


class HealthCheckService:
    def __init__(
        self,
        postgres_database: PostgresDatabase,
        kafka_broker: KafkaBroker,
    ) -> None:
        self._postgres_database = postgres_database
        self._kafka_broker = kafka_broker
        self._healthcheck_result = HealthCheckResult()

    async def return_status(self) -> HealthCheckResult:
        await self._collect_statuses()
        return self._healthcheck_result

    async def return_readiness(self) -> None:
        statuses = await self.return_status()
        if not statuses.is_all_ok():
            raise HealthCheckError()

    @cached_property
    def _checks(self) -> list[Callable]:
        checks = [
            self._set_postgres_status,
            self._set_kafka_status,
        ]
        return checks

    async def _collect_statuses(self) -> None:
        await asyncio.gather(*[check() for check in self._checks])

    async def _set_postgres_status(self) -> None:
        async with self._postgres_database.session() as session:
            try:
                result = await session.scalar(text("SELECT 1;"))
                self._healthcheck_result.db_postgres = HealthStatus.from_bool(result == 1)
            except Exception as exc:
                self._healthcheck_result.db_postgres = HealthStatus.error
                logger.error(f"PostgreSQL healthcheck error - {exc}")

    async def _set_kafka_status(self) -> None:
        try:
            # Простая проверка статуса брокера Kafka
            if hasattr(self._kafka_broker, '_connection') and self._kafka_broker._connection:
                self._healthcheck_result.kafka = HealthStatus.ok
            else:
                self._healthcheck_result.kafka = HealthStatus.error
        except Exception as exc:
            self._healthcheck_result.kafka = HealthStatus.error
            logger.error(f"Kafka healthcheck error - {exc}")
