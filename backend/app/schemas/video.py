from datetime import datetime

from pydantic import BaseModel, Field

from app.models.script import Scene
from app.models.status import ProjectStatus


class CreateVideoRequest(BaseModel):
    prompt: str = Field(
        min_length=10,
        max_length=1000,
    )


class CreateVideoResponse(BaseModel):
    project_id: str
    status: ProjectStatus


class ProjectResponse(BaseModel):
    project_id: str
    prompt: str
    status: ProjectStatus
    created_at: datetime
    title: str | None = None
    scenes: list[Scene] = Field(default_factory=list)
    subtitle_path: str | None = None
    video_path: str | None = None
