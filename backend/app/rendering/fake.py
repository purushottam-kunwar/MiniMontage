from app.models.project import Project
from app.rendering.base import Renderer


class FakeRenderer(Renderer):
    """Writes a tiny stub file instead of encoding — lets the render use case and
    status transitions be tested with no ffmpeg and no real media."""

    def __init__(self) -> None:
        self.rendered: list[str] = []

    async def render(self, project: Project, output_path: str) -> None:
        self.rendered.append(project.id)
        with open(output_path, "wb") as handle:
            handle.write(b"fake-video")
