from app.media.download import DownloadManager, FakeDownloader
from app.models.script import Scene
from app.providers.media.fake import FakeMediaProvider, sample_result
from app.tools.media_tool import MediaTool


def _scene(keywords: list[str]) -> Scene:
    return Scene(
        description="A wide shot",
        narration="Narration.",
        keywords=keywords,
        duration_seconds=5,
    )


def _tool(tmp_path) -> tuple[MediaTool, FakeMediaProvider]:
    provider = FakeMediaProvider(sample_result())
    tool = MediaTool(provider, DownloadManager(str(tmp_path), FakeDownloader()))
    return tool, provider


async def test_query_is_anchored_with_the_subject(tmp_path):
    tool, provider = _tool(tmp_path)

    # Generic LLM keywords: without anchoring this searched "climbing summit
    # adventure" and returned unrelated images.
    await tool.fetch_for_scene(
        _scene(["climbing", "summit", "adventure"]), subject="Mount Everest"
    )

    assert provider.queries == ["Mount Everest climbing summit adventure"]


async def test_subject_is_not_duplicated_when_already_present(tmp_path):
    tool, provider = _tool(tmp_path)

    await tool.fetch_for_scene(
        _scene(["Mount Everest summit", "snow"]), subject="Mount Everest"
    )

    assert provider.queries == ["Mount Everest summit snow"]


async def test_without_subject_keywords_are_used_as_is(tmp_path):
    tool, provider = _tool(tmp_path)

    await tool.fetch_for_scene(_scene(["tea", "cup"]))

    assert provider.queries == ["tea cup"]


async def test_falls_back_to_subject_alone_when_specific_query_misses(tmp_path):
    # A provider that never matches: the tool must retry with just the subject,
    # then give up gracefully (None) rather than error.
    provider = FakeMediaProvider(None)
    tool = MediaTool(provider, DownloadManager(str(tmp_path), FakeDownloader()))

    asset = await tool.fetch_for_scene(
        _scene(["climbing", "summit", "adventure"]), subject="Mount Everest"
    )

    assert asset is None
    assert provider.queries == [
        "Mount Everest climbing summit adventure",
        "Mount Everest",
    ]
