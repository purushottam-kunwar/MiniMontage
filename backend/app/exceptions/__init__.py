class MiniMontageError(Exception):
    """Base class for all domain-level errors."""


class ProjectNotFoundError(MiniMontageError):
    def __init__(self, project_id: str) -> None:
        super().__init__(f"Project {project_id!r} not found")
        self.project_id = project_id


class ScriptGenerationError(MiniMontageError):
    """The LLM did not return output that validates into a Script, even on retry."""


class MediaRetrievalError(MiniMontageError):
    """Media was requested for a project that has no script yet."""


class NarrationError(MiniMontageError):
    """Narration could not be generated (no script, or the TTS engine failed)."""


class SubtitleError(MiniMontageError):
    """Subtitles were requested for a project that has no script yet."""


class RenderError(MiniMontageError):
    """Rendering was requested for a project that has no script yet (precondition)."""


class RenderingFailedError(MiniMontageError):
    """The renderer itself failed (e.g. ffmpeg returned non-zero) — a server fault."""


class AgentError(MiniMontageError):
    """The planning agent could not drive the project to completion."""
