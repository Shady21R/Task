from enum import Enum

from pydantic import BaseModel


class HealthStatus(str, Enum):
    ok = "ok"
    error = "error"
    unchecked = "unchecked"

    @staticmethod
    def from_bool(is_ok: bool) -> "HealthStatus":
        return HealthStatus.ok if is_ok else HealthStatus.error


class HealthCheckResult(BaseModel):
    db_postgres: HealthStatus = HealthStatus.unchecked
    kafka: HealthStatus = HealthStatus.unchecked

    def is_all_ok(self) -> bool:
        """Проверяет, что все компоненты работают (не в статусе error)"""
        fields = self.__class__.model_json_schema().get("properties", [])
        fields_bool_values = (getattr(self, field) != HealthStatus.error for field in fields)
        return all(fields_bool_values)
