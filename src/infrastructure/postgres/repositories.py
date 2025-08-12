from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, insert, update, delete, func
from core.logger import get_logger, log
from schemas.tasks import Task, CreateTask, UpdateTask
from infrastructure.postgres.models import TaskModel

logger = get_logger(__name__)


class TaskRepository:
    @log(logger)
    async def create(self, session: AsyncSession, task: CreateTask) -> Task:
        query = insert(TaskModel).values(**task.model_dump()).returning(TaskModel)
        result = await session.scalar(query)
        return Task.model_validate(result)

    @log(logger)
    async def get_by_id(self, session: AsyncSession, task_id: int) -> Task | None:
        query = select(TaskModel).where(TaskModel.id == task_id)
        result = await session.execute(query)
        task = result.scalar_one_or_none()
        return Task.model_validate(task) if task else None

    @log(logger)
    async def get_all(self, session: AsyncSession, limit: int = 100, offset: int = 0) -> list[Task]:
        query = select(TaskModel).limit(limit).offset(offset).order_by(TaskModel.created_at.desc())
        result = await session.execute(query)
        tasks = result.scalars().all()
        return [Task.model_validate(task) for task in tasks]
    
    @log(logger)
    async def count_all(self, session: AsyncSession) -> int:
        query = select(func.count(TaskModel.id))
        result = await session.scalar(query)
        return result or 0

    @log(logger)
    async def update(self, session: AsyncSession, task_id: int, task: UpdateTask) -> Task:
        query = update(TaskModel).where(TaskModel.id == task_id).values(**task.model_dump()).returning(TaskModel)
        result = await session.execute(query)
        task = result.scalar_one_or_none()
        if task is None:
            raise ValueError(f"TaskModel with id {task_id} not found")
        return Task.model_validate(task)

    @log(logger)
    async def delete(self, session: AsyncSession, task_id: int) -> None:
        query = delete(TaskModel).where(TaskModel.id == task_id)
        result = await session.execute(query)
        if result.rowcount == 0:
            raise ValueError(f"TaskModel with id {task_id} not found")