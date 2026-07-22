from pydantic import BaseModel, Field

from app.models.asset import Asset, AudioAsset


class Scene(BaseModel):
    """A domain value object: one shot of the final video.

    Owned by a Project. Keywords drive media search; ``asset`` is filled in by the
    media step (Phase 3) and stays None until then.
    """

    description: str = Field(min_length=1)
    narration: str = Field(min_length=1)
    keywords: list[str] = Field(min_length=1)
    duration_seconds: float = Field(gt=0, le=60)
    asset: Asset | None = None
    voice: AudioAsset | None = None


class Script(BaseModel):
    """The structured plan an LLM must produce from a free-text prompt.

    This is the *contract*. The LLM's raw text is only accepted once it validates
    into this shape — that is what turns an unreliable text generator into a
    dependable step in the pipeline.
    """

    title: str = Field(min_length=1)
    total_duration_seconds: float = Field(gt=0)
    scenes: list[Scene] = Field(min_length=1)
