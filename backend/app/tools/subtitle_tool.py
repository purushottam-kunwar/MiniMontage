import os

from app.models.script import Scene


def render_srt(scenes: list[Scene]) -> str:
    """Build a SubRip (.srt) document from scenes — a pure function, no I/O.

    Each scene becomes one cue whose text is its narration. The cue's length is the
    measured narration duration when available, otherwise the script's planned
    duration. A running clock chains the cues end-to-end so timings never overlap.
    Being pure makes exact timestamps trivial to unit test.
    """
    blocks: list[str] = []
    start = 0.0
    for index, scene in enumerate(scenes, start=1):
        duration = (
            scene.voice.duration_seconds
            if scene.voice is not None
            else scene.duration_seconds
        )
        end = start + duration
        blocks.append(
            f"{index}\n{_timestamp(start)} --> {_timestamp(end)}\n{scene.narration}\n"
        )
        start = end
    return "\n".join(blocks)


def _timestamp(seconds: float) -> str:
    milliseconds = int(round(seconds * 1000))
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    secs, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"


class SubtitleTool:
    """Writes the .srt for a project to local storage and returns its path."""

    def __init__(self, storage_dir: str) -> None:
        self._dir = storage_dir
        os.makedirs(self._dir, exist_ok=True)

    def generate(self, name: str, scenes: list[Scene]) -> str:
        path = os.path.join(self._dir, f"{name}.srt")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(render_srt(scenes))
        return path
