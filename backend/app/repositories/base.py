from abc import ABC, abstractmethod

from app.models.project import Project


class ProjectRepository(ABC):
    """The persistence seam. Services depend on THIS, never on a concrete store.

    Methods are ``async`` even where an implementation is synchronous underneath,
    so that swapping in a genuinely async backend (aiosqlite, an async ORM) never
    forces a change on any caller. This is Dependency Inversion in practice.
    """

    @abstractmethod
    async def add(self, project: Project) -> None:
        """Persist a new project."""

    @abstractmethod
    async def get(self, project_id: str) -> Project | None:
        """Return the project, or None if it does not exist."""

    @abstractmethod
    async def update(self, project: Project) -> None:
        """Persist changes to an existing project.

        Raises ProjectNotFoundError if it was never added.
        """
