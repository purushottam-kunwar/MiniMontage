from app.core.config import Settings
from app.rendering.base import Renderer
from app.rendering.fake import FakeRenderer
from app.rendering.ffmpeg import FFmpegRenderer


def build_renderer(settings: Settings) -> Renderer:
    """Select the renderer from config — the render Strategy's selection point."""
    renderer = settings.RENDERER.lower()
    if renderer == "fake":
        return FakeRenderer()
    if renderer == "ffmpeg":
        return FFmpegRenderer()
    raise ValueError(f"Unknown RENDERER: {settings.RENDERER!r}")
