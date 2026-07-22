import os

from app.exceptions import (
    MediaRetrievalError,
    NarrationError,
    ProjectNotFoundError,
    RenderError,
    ScriptGenerationError,
    SubtitleError,
)
from app.models.project import Project
from app.models.status import ProjectStatus
from app.rendering.base import Renderer
from app.repositories.base import ProjectRepository
from app.tools.media_tool import MediaTool
from app.tools.narration_tool import NarrationTool
from app.tools.script_tool import ScriptTool
from app.tools.subtitle_tool import SubtitleTool
from app.workflow.engine import Workflow
from app.workflow.step import WorkflowStep


class VideoService:
    """Coordinates the video-generation use cases.

    It orchestrates domain steps and status transitions; it never talks to an LLM,
    a media API, or a database directly. Collaborators are injected as abstractions
    (a repository and tools), so the service is unit-tested with an in-memory repo
    and fake-backed tools — no database, no network.
    """

    def __init__(
        self,
        projects: ProjectRepository,
        script_tool: ScriptTool,
        media_tool: MediaTool,
        narration_tool: NarrationTool,
        subtitle_tool: SubtitleTool,
        renderer: Renderer,
        storage_dir: str,
    ) -> None:
        self._projects = projects
        self._script_tool = script_tool
        self._media_tool = media_tool
        self._narration_tool = narration_tool
        self._subtitle_tool = subtitle_tool
        self._renderer = renderer
        self._storage_dir = storage_dir

    async def create_project(self, prompt: str) -> Project:
        project = Project(prompt=prompt)
        await self._projects.add(project)
        return project

    async def get_project(self, project_id: str) -> Project | None:
        return await self._projects.get(project_id)

    async def generate_script(self, project_id: str) -> Project:
        project = await self._require(project_id)

        project.status = ProjectStatus.SCRIPT_GENERATING
        await self._projects.update(project)

        try:
            script = await self._script_tool.generate(project.prompt)
        except ScriptGenerationError:
            project.status = ProjectStatus.FAILED
            await self._projects.update(project)
            raise

        project.title = script.title
        project.scenes = script.scenes
        project.status = ProjectStatus.SCRIPT_READY
        await self._projects.update(project)
        return project

    async def gather_media(self, project_id: str) -> Project:
        project = await self._require(project_id)
        if not project.scenes:
            raise MediaRetrievalError(
                f"Project {project_id!r} has no script; generate one first"
            )

        project.status = ProjectStatus.MEDIA_DOWNLOADING
        await self._projects.update(project)

        try:
            for scene in project.scenes:
                # A missing match leaves scene.asset None — a tolerable partial
                # result. Real errors (network/disk) propagate to the except below.
                # The title anchors every search to the video's actual subject.
                scene.asset = await self._media_tool.fetch_for_scene(
                    scene, subject=project.title
                )
        except Exception:
            project.status = ProjectStatus.FAILED
            await self._projects.update(project)
            raise

        project.status = ProjectStatus.MEDIA_READY
        await self._projects.update(project)
        return project

    async def generate_narration(self, project_id: str) -> Project:
        project = await self._require(project_id)
        if not project.scenes:
            raise NarrationError(
                f"Project {project_id!r} has no script; generate one first"
            )

        project.status = ProjectStatus.NARRATING
        await self._projects.update(project)

        try:
            for scene in project.scenes:
                scene.voice = await self._narration_tool.narrate(scene.narration)
        except Exception:
            project.status = ProjectStatus.FAILED
            await self._projects.update(project)
            raise

        project.status = ProjectStatus.NARRATION_READY
        await self._projects.update(project)
        return project

    async def generate_subtitles(self, project_id: str) -> Project:
        project = await self._require(project_id)
        if not project.scenes:
            raise SubtitleError(
                f"Project {project_id!r} has no script; generate one first"
            )

        # Pure, fast, local — no in-progress status needed.
        project.subtitle_path = self._subtitle_tool.generate(project.id, project.scenes)
        project.status = ProjectStatus.SUBTITLES_READY
        await self._projects.update(project)
        return project

    async def render(self, project_id: str) -> Project:
        project = await self._require(project_id)
        if not project.scenes:
            raise RenderError(
                f"Project {project_id!r} has no script; generate one first"
            )

        project.status = ProjectStatus.RENDERING
        await self._projects.update(project)

        output_path = os.path.join(self._storage_dir, f"{project.id}.mp4")
        try:
            await self._renderer.render(project, output_path)
        except Exception:
            project.status = ProjectStatus.FAILED
            await self._projects.update(project)
            raise

        project.video_path = output_path
        project.status = ProjectStatus.COMPLETED
        await self._projects.update(project)
        return project

    def pipeline(self) -> list[WorkflowStep]:
        """The default end-to-end pipeline, as ordered, modular steps.

        Defined here because the service owns the operations. Reordering or trimming
        the pipeline is a change to this one list — nothing else.
        """
        return [
            WorkflowStep("script", self.generate_script),
            WorkflowStep("media", self.gather_media),
            WorkflowStep("narration", self.generate_narration),
            WorkflowStep("subtitles", self.generate_subtitles),
            WorkflowStep("render", self.render),
        ]

    async def generate(self, project_id: str) -> Project:
        """Run the whole pipeline for a project via the workflow engine."""
        return await Workflow(self.pipeline()).run(project_id)

    async def _require(self, project_id: str) -> Project:
        project = await self._projects.get(project_id)
        if project is None:
            raise ProjectNotFoundError(project_id)
        return project
