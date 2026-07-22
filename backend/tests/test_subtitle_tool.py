import os

from app.models.asset import AudioAsset
from app.models.script import Scene
from app.tools.subtitle_tool import SubtitleTool, render_srt


def _scene(narration: str, planned: float, voice_seconds: float | None = None) -> Scene:
    voice = (
        AudioAsset(local_path="x.wav", duration_seconds=voice_seconds)
        if voice_seconds is not None
        else None
    )
    return Scene(
        description="d",
        narration=narration,
        keywords=["k"],
        duration_seconds=planned,
        voice=voice,
    )


def test_render_srt_uses_measured_voice_durations_and_chains_time():
    scenes = [
        _scene("First line.", planned=30, voice_seconds=2.0),
        _scene("Second line.", planned=30, voice_seconds=1.5),
    ]

    srt = render_srt(scenes)

    assert srt == (
        "1\n00:00:00,000 --> 00:00:02,000\nFirst line.\n"
        "\n"
        "2\n00:00:02,000 --> 00:00:03,500\nSecond line.\n"
    )


def test_render_srt_falls_back_to_planned_duration_without_voice():
    scenes = [_scene("Only planned.", planned=3.0)]

    srt = render_srt(scenes)

    assert "00:00:00,000 --> 00:00:03,000" in srt


def test_subtitle_tool_writes_file(tmp_path):
    tool = SubtitleTool(str(tmp_path))
    scenes = [_scene("Hello.", planned=1.0, voice_seconds=1.0)]

    path = tool.generate("proj-123", scenes)

    assert os.path.exists(path)
    assert path.endswith("proj-123.srt")
    with open(path, encoding="utf-8") as handle:
        assert "Hello." in handle.read()
