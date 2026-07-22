import pytest

from app.exceptions import (
    MediaRetrievalError,
    NarrationError,
    ProjectNotFoundError,
    RenderError,
    ScriptGenerationError,
    SubtitleError,
)
from app.media.download import DownloadManager, FakeDownloader
from app.models.status import ProjectStatus
from app.providers.llm.fake import FakeLLMProvider
from app.providers.media.fake import FakeMediaProvider, sample_result
from app.providers.tts.fake import FakeTTSProvider
from app.rendering.fake import FakeRenderer
from app.repositories.memory import InMemoryProjectRepository
from app.services.video_service import VideoService
from app.tools.media_tool import MediaTool
from app.tools.narration_tool import NarrationTool
from app.tools.script_tool import ScriptTool
from app.tools.subtitle_tool import SubtitleTool

VALID_SCRIPT_JSON = (
    '{"title": "Tea", "total_duration_seconds": 20, "scenes": ['
    '{"description": "A steaming cup", "narration": "Tea warms the soul.", '
    '"keywords": ["tea", "cup"], "duration_seconds": 20}]}'
)


def _service(tmp_path, *, replies=None, media_match=True) -> VideoService:
    provider = FakeLLMProvider(replies or [VALID_SCRIPT_JSON])
    media_provider = FakeMediaProvider(sample_result() if media_match else None)
    media_tool = MediaTool(
        media_provider,
        DownloadManager(str(tmp_path), FakeDownloader()),
    )
    narration_tool = NarrationTool(FakeTTSProvider(), str(tmp_path))
    subtitle_tool = SubtitleTool(str(tmp_path))
    return VideoService(
        InMemoryProjectRepository(),
        ScriptTool(provider),
        media_tool,
        narration_tool,
        subtitle_tool,
        FakeRenderer(),
        str(tmp_path),
    )


async def test_create_project_persists_and_returns_created(tmp_path):
    service = _service(tmp_path)

    project = await service.create_project("A short film about tea.")

    assert project.id
    assert project.status is ProjectStatus.CREATED


async def test_get_unknown_project_returns_none(tmp_path):
    assert await _service(tmp_path).get_project("does-not-exist") is None


async def test_generate_script_populates_scenes_and_marks_ready(tmp_path):
    service = _service(tmp_path)
    created = await service.create_project("A short film about tea.")

    updated = await service.generate_script(created.id)

    assert updated.status is ProjectStatus.SCRIPT_READY
    assert updated.title == "Tea"
    assert len(updated.scenes) == 1

    reloaded = await service.get_project(created.id)
    assert reloaded is not None
    assert reloaded.status is ProjectStatus.SCRIPT_READY


async def test_generate_script_marks_failed_when_llm_output_is_invalid(tmp_path):
    service = _service(tmp_path, replies=["garbage", "still garbage"])
    created = await service.create_project("A short film about tea.")

    with pytest.raises(ScriptGenerationError):
        await service.generate_script(created.id)

    reloaded = await service.get_project(created.id)
    assert reloaded is not None
    assert reloaded.status is ProjectStatus.FAILED


async def test_generate_script_for_unknown_project_raises(tmp_path):
    with pytest.raises(ProjectNotFoundError):
        await _service(tmp_path).generate_script("does-not-exist")


async def test_gather_media_downloads_and_attaches_assets(tmp_path):
    service = _service(tmp_path)
    created = await service.create_project("A short film about tea.")
    await service.generate_script(created.id)

    updated = await service.gather_media(created.id)

    assert updated.status is ProjectStatus.MEDIA_READY
    asset = updated.scenes[0].asset
    assert asset is not None
    assert asset.provider == "fake"
    # The file was actually written to storage.
    import os

    assert os.path.exists(asset.local_path)


async def test_gather_media_tolerates_no_match(tmp_path):
    service = _service(tmp_path, media_match=False)
    created = await service.create_project("A short film about tea.")
    await service.generate_script(created.id)

    updated = await service.gather_media(created.id)

    assert updated.status is ProjectStatus.MEDIA_READY
    assert updated.scenes[0].asset is None


async def test_gather_media_without_a_script_raises(tmp_path):
    service = _service(tmp_path)
    created = await service.create_project("A short film about tea.")

    with pytest.raises(MediaRetrievalError):
        await service.gather_media(created.id)


async def test_generate_narration_attaches_voice_with_duration(tmp_path):
    service = _service(tmp_path)
    created = await service.create_project("A short film about tea.")
    await service.generate_script(created.id)

    updated = await service.generate_narration(created.id)

    assert updated.status is ProjectStatus.NARRATION_READY
    voice = updated.scenes[0].voice
    assert voice is not None
    assert voice.duration_seconds > 0

    import os

    assert os.path.exists(voice.local_path)


async def test_generate_narration_without_a_script_raises(tmp_path):
    service = _service(tmp_path)
    created = await service.create_project("A short film about tea.")

    with pytest.raises(NarrationError):
        await service.generate_narration(created.id)


async def test_generate_subtitles_writes_srt_and_marks_ready(tmp_path):
    service = _service(tmp_path)
    created = await service.create_project("A short film about tea.")
    await service.generate_script(created.id)

    updated = await service.generate_subtitles(created.id)

    assert updated.status is ProjectStatus.SUBTITLES_READY
    assert updated.subtitle_path is not None

    import os

    assert os.path.exists(updated.subtitle_path)


async def test_generate_subtitles_without_a_script_raises(tmp_path):
    service = _service(tmp_path)
    created = await service.create_project("A short film about tea.")

    with pytest.raises(SubtitleError):
        await service.generate_subtitles(created.id)


async def test_render_writes_video_and_marks_completed(tmp_path):
    service = _service(tmp_path)
    created = await service.create_project("A short film about tea.")
    await service.generate_script(created.id)

    updated = await service.render(created.id)

    assert updated.status is ProjectStatus.COMPLETED
    assert updated.video_path is not None

    import os

    assert os.path.exists(updated.video_path)


async def test_render_without_a_script_raises(tmp_path):
    service = _service(tmp_path)
    created = await service.create_project("A short film about tea.")

    with pytest.raises(RenderError):
        await service.render(created.id)
