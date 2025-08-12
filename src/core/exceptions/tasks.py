from typing import Final

from fastapi import HTTPException
from starlette import status


class TaskServiceError(Exception):
    """Базовое исключение для Task Service"""
    pass


class TaskNotFoundError(TaskServiceError):
    message: str

    def __init__(self, task_id: int) -> None:
        self.message = f"Task with id {task_id} not found"
        super().__init__(self.message)


class DatabaseError(TaskServiceError):
    message: str

    def __init__(self, detail: str) -> None:
        self.message = detail
        super().__init__(detail)


class KafkaConnectionError(TaskServiceError):
    message: str

    def __init__(self, detail: str) -> None:
        self.message = detail
        super().__init__(detail)


class TaskValidationError(HTTPException):
    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=self.message)


class CacheError(TaskServiceError):
    _ERROR_MESSAGE_TEMPLATE: Final[str] = "Cache error: {error}"

    def __init__(self, error: str) -> None:
        self.message = self._ERROR_MESSAGE_TEMPLATE.format(error=error)
        super().__init__(self.message)
