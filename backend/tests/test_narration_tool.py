import os

from app.providers.tts.fake import FakeTTSProvider
from app.tools.narration_tool import NarrationTool


async def test_narrate_produces_audio_asset_with_measured_duration(tmp_path):
    tts = FakeTTSProvider(duration_seconds=0.5)
    tool = NarrationTool(tts, str(tmp_path))

    asset = await tool.narrate("The roof of the world.")

    assert os.path.exists(asset.local_path)
    assert abs(asset.duration_seconds - 0.5) < 0.05
    assert len(tts.calls) == 1


async def test_identical_text_is_synthesized_once(tmp_path):
    tts = FakeTTSProvider()
    tool = NarrationTool(tts, str(tmp_path))

    first = await tool.narrate("Repeat me.")
    second = await tool.narrate("Repeat me.")

    assert first.local_path == second.local_path
    assert len(tts.calls) == 1  # cache hit on the second call


async def test_different_text_gets_different_files(tmp_path):
    tts = FakeTTSProvider()
    tool = NarrationTool(tts, str(tmp_path))

    a = await tool.narrate("Line one.")
    b = await tool.narrate("Line two.")

    assert a.local_path != b.local_path
    assert len(tts.calls) == 2
