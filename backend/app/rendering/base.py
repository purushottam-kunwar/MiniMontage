from abc import ABC, abstractmethod

from app.models.project import Project


class Renderer(ABC):
    """Turns a fully-prepared Project into a video file at ``output_path``.

    The seam that isolates the messy world of media encoding from the rest of the
    app. A real implementation shells out to ffmpeg; a fake writes a stub so the
    orchestration can be tested with no binary and no encoding.
    """

    @abstractmethod
    async def render(self, project: Project, output_path: str) -> None:
        ...
