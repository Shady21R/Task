from core.logger import get_logger
from infrastructure.postgres.database import PostgresDatabase
from infrastructure.postgres.repositories import TaskRepository
from schemas.tasks import Task
from core.exceptions.tasks import DatabaseError

logger = get_logger(__name__)


class GetTaskUseCase:
    def __init__(self, db: PostgresDatabase, repo: TaskRepository):
        self.db = db
        self.repo = repo

    async def execute(self, task_id: int) -> Task | None:
        try:
            async with self.db.session() as session:
                return await self.repo.get_by_id(session, task_id)
        except Exception as e:
            logger.exception(f"Database error in GetTaskUseCase: {str(e)}")
            raise DatabaseError(f"Failed to retrieve task {task_id}: {str(e)}")