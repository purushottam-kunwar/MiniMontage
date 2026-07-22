from enum import Enum

from pydantic import BaseModel, Field


class AssetKind(str, Enum):
    IMAGE = "IMAGE"
    VIDEO = "VIDEO"


class MediaResult(BaseModel):
    """A remote candidate returned by a MediaProvider — not yet downloaded."""

    kind: AssetKind
    url: str = Field(min_length=1)
    provider: str
    source_page: str | None = None


class Asset(BaseModel):
    """A downloaded media file living on local storage, ready for rendering."""

    kind: AssetKind
    source_url: str
    provider: str
    local_path: str


class AudioAsset(BaseModel):
    """Generated narration audio. Duration drives subtitle timing and rendering."""

    local_path: str
    duration_seconds: float = Field(gt=0)
