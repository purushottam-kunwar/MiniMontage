from app.models.project import Project
from app.models.status import ProjectStatus

# The happy-path ladder: each completed state points at the step that advances it.
_READY_LADDER: dict[ProjectStatus, str | None] = {
    ProjectStatus.CREATED: "script",
    ProjectStatus.SCRIPT_READY: "media",
    ProjectStatus.MEDIA_READY: "narration",
    ProjectStatus.NARRATION_READY: "subtitles",
    ProjectStatus.SUBTITLES_READY: "render",
    ProjectStatus.COMPLETED: None,
}

# An interrupted in-progress state resumes by re-running the step it was on.
_IN_PROGRESS: dict[ProjectStatus, str] = {
    ProjectStatus.SCRIPT_GENERATING: "script",
    ProjectStatus.MEDIA_DOWNLOADING: "media",
    ProjectStatus.NARRATING: "narration",
    ProjectStatus.RENDERING: "render",
}


def plan_next(project: Project) -> str | None:
    """Decide the next step from the project's observed state — a pure function.

    Returns the step name to run, or None when the project is complete. Because it
    reads *current* state rather than assuming a starting point, the agent it drives
    is resumable: hand it a project at any stage and it finishes from there.
    """
    status = project.status
    if status in _READY_LADDER:
        return _READY_LADDER[status]
    if status in _IN_PROGRESS:
        return _IN_PROGRESS[status]
    if status is ProjectStatus.FAILED:
        # Restart the pipeline. Media downloads and narration are content-cached,
        # so re-running earlier steps is cheap rather than wasteful.
        return "script"
    return None
