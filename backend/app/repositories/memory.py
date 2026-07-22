from app.exceptions import ProjectNotFoundError
from app.models.project import Project
from app.repositories.base import ProjectRepository


class InMemoryProjectRepository(ProjectRepository):
    """Dict-backed store for tests and local experiments.

    Copies on the way in and out so callers cannot mutate stored state by holding
    a reference — the same isolation a real database gives you for free.
    """

    def __init__(self) -> None:
        self._store: dict[str, Project] = {}

    async def add(self, project: Project) -> None:
        self._store[project.id] = project.model_copy(deep=True)

    async def get(self, project_id: str) -> Project | None:
        stored = self._store.get(project_id)
        return stored.model_copy(deep=True) if stored is not None else None

    async def update(self, project: Project) -> None:
        if project.id not in self._store:
            raise ProjectNotFoundError(project.id)
        self._store[project.id] = project.model_copy(deep=True)
