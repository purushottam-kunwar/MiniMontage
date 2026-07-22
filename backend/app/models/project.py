from datetime import datetime, timezone
from uuid import uuid4

from pydantic import BaseModel, Field

from app.models.script import Scene
from app.models.status import ProjectStatus


def _new_id() -> str:
    return str(uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Project(BaseModel):
    """The domain aggregate. Everything the system produces hangs off a Project.

    This is deliberately independent of both the API wire shape (``app.schemas``)
    and any persistence framework. The repository is responsible for translating
    it to and from storage.
    """

    id: str = Field(default_factory=_new_id)
    prompt: str
    status: ProjectStatus = ProjectStatus.CREATED
    created_at: datetime = Field(default_factory=_now)

    # Populated once the script step runs (Phase 2).
    title: str | None = None
    scenes: list[Scene] = Field(default_factory=list)

    # Project-level output artifacts, filled by later phases.
    subtitle_path: str | None = None
    video_path: str | None = None
