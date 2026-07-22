import json
import sqlite3
from datetime import datetime

from app.exceptions import ProjectNotFoundError
from app.models.project import Project
from app.models.script import Scene
from app.models.status import ProjectStatus
from app.repositories.base import ProjectRepository


class SQLiteProjectRepository(ProjectRepository):
    """SQLite-backed store built on the stdlib driver.

    Scenes are stored as a JSON blob in a single column. That is the pragmatic
    choice while a Project is the only aggregate and we never query *inside* a
    scene. When we do (e.g. "find projects using keyword X"), scenes graduate to
    their own table — a change confined to this file, thanks to the interface.

    Note: sqlite3 is synchronous, so these ``async`` methods briefly block the
    event loop. Acceptable at this scale; isolated here if it ever isn't.
    """

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._conn = connection
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id            TEXT PRIMARY KEY,
                prompt        TEXT NOT NULL,
                status        TEXT NOT NULL,
                created_at    TEXT NOT NULL,
                title         TEXT,
                scenes        TEXT NOT NULL DEFAULT '[]',
                subtitle_path TEXT,
                video_path    TEXT
            )
            """
        )
        self._conn.commit()

    async def add(self, project: Project) -> None:
        self._conn.execute(
            """
            INSERT INTO projects
                (id, prompt, status, created_at, title, scenes, subtitle_path, video_path)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            self._row(project),
        )
        self._conn.commit()

    async def update(self, project: Project) -> None:
        cursor = self._conn.execute(
            """
            UPDATE projects
               SET prompt = ?, status = ?, created_at = ?, title = ?,
                   scenes = ?, subtitle_path = ?, video_path = ?
             WHERE id = ?
            """,
            (*self._row(project)[1:], project.id),
        )
        self._conn.commit()
        if cursor.rowcount == 0:
            raise ProjectNotFoundError(project.id)

    async def get(self, project_id: str) -> Project | None:
        row = self._conn.execute(
            """
            SELECT id, prompt, status, created_at, title, scenes,
                   subtitle_path, video_path
              FROM projects WHERE id = ?
            """,
            (project_id,),
        ).fetchone()
        if row is None:
            return None
        return Project(
            id=row[0],
            prompt=row[1],
            status=ProjectStatus(row[2]),
            created_at=datetime.fromisoformat(row[3]),
            title=row[4],
            scenes=[Scene.model_validate(item) for item in json.loads(row[5])],
            subtitle_path=row[6],
            video_path=row[7],
        )

    @staticmethod
    def _row(
        project: Project,
    ) -> tuple[str, str, str, str, str | None, str, str | None, str | None]:
        return (
            project.id,
            project.prompt,
            project.status.value,
            project.created_at.isoformat(),
            project.title,
            json.dumps([scene.model_dump() for scene in project.scenes]),
            project.subtitle_path,
            project.video_path,
        )
