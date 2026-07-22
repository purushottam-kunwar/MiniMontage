import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_video_service
from app.core.config import settings
from app.main import app
from app.media.download import DownloadManager, FakeDownloader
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
    '{"title": "Everest", "total_duration_seconds": 10, "scenes": ['
    '{"description": "Summit at dawn", "narration": "The roof of the world.", '
    '"keywords": ["everest", "dawn"], "duration_seconds": 10}]}'
)


@pytest.fixture
def client(tmp_path):
    """A client whose service is backed by in-memory + fake everything.

    Overriding the single DI seam swaps the entire stack — persistence, the
    language model, and the media provider/downloader — which is the whole reason
    that seam exists. No SQLite file, no network, no API key.
    """
    script_tool = ScriptTool(FakeLLMProvider([VALID_SCRIPT_JSON]))
    media_tool = MediaTool(
        FakeMediaProvider(sample_result()),
        DownloadManager(str(tmp_path), FakeDownloader()),
    )
    narration_tool = NarrationTool(FakeTTSProvider(), str(tmp_path))
    subtitle_tool = SubtitleTool(str(tmp_path))
    service = VideoService(
        InMemoryProjectRepository(),
        script_tool,
        media_tool,
        narration_tool,
        subtitle_tool,
        FakeRenderer(),
        str(tmp_path),
    )
    app.dependency_overrides[get_video_service] = lambda: service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_health_reports_ok_and_providers(client):
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "llm_provider" in body


def test_create_video_returns_201_and_created_status(client):
    response = client.post(
        f"{settings.API_PREFIX}/videos",
        json={"prompt": "Create a 30-second documentary about Mount Everest."},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["project_id"]
    assert body["status"] == "CREATED"


def test_create_then_get_video(client):
    created = client.post(
        f"{settings.API_PREFIX}/videos",
        json={"prompt": "Create a 30-second documentary about Mount Everest."},
    ).json()

    response = client.get(f"{settings.API_PREFIX}/videos/{created['project_id']}")

    assert response.status_code == 200
    body = response.json()
    assert body["project_id"] == created["project_id"]
    assert body["prompt"].startswith("Create a 30-second")


def test_get_unknown_video_returns_404(client):
    response = client.get(f"{settings.API_PREFIX}/videos/nope")

    assert response.status_code == 404


def test_generate_script_flow(client):
    project_id = client.post(
        f"{settings.API_PREFIX}/videos",
        json={"prompt": "Create a 30-second documentary about Mount Everest."},
    ).json()["project_id"]

    response = client.post(f"{settings.API_PREFIX}/videos/{project_id}/script")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "SCRIPT_READY"
    assert body["title"] == "Everest"
    assert body["scenes"][0]["keywords"] == ["everest", "dawn"]


def test_generate_script_for_unknown_project_returns_404(client):
    response = client.post(f"{settings.API_PREFIX}/videos/nope/script")

    assert response.status_code == 404


def test_media_flow_attaches_assets(client):
    project_id = client.post(
        f"{settings.API_PREFIX}/videos",
        json={"prompt": "Create a 30-second documentary about Mount Everest."},
    ).json()["project_id"]
    client.post(f"{settings.API_PREFIX}/videos/{project_id}/script")

    response = client.post(f"{settings.API_PREFIX}/videos/{project_id}/media")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "MEDIA_READY"
    assert body["scenes"][0]["asset"]["provider"] == "fake"


def test_media_before_script_returns_409(client):
    project_id = client.post(
        f"{settings.API_PREFIX}/videos",
        json={"prompt": "Create a 30-second documentary about Mount Everest."},
    ).json()["project_id"]

    response = client.post(f"{settings.API_PREFIX}/videos/{project_id}/media")

    assert response.status_code == 409


def test_narration_flow_attaches_voice(client):
    project_id = client.post(
        f"{settings.API_PREFIX}/videos",
        json={"prompt": "Create a 30-second documentary about Mount Everest."},
    ).json()["project_id"]
    client.post(f"{settings.API_PREFIX}/videos/{project_id}/script")

    response = client.post(f"{settings.API_PREFIX}/videos/{project_id}/narration")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "NARRATION_READY"
    assert body["scenes"][0]["voice"]["duration_seconds"] > 0


def test_subtitles_flow_sets_path(client):
    project_id = client.post(
        f"{settings.API_PREFIX}/videos",
        json={"prompt": "Create a 30-second documentary about Mount Everest."},
    ).json()["project_id"]
    client.post(f"{settings.API_PREFIX}/videos/{project_id}/script")
    client.post(f"{settings.API_PREFIX}/videos/{project_id}/narration")

    response = client.post(f"{settings.API_PREFIX}/videos/{project_id}/subtitles")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "SUBTITLES_READY"
    assert body["subtitle_path"].endswith(".srt")


def test_render_then_download_flow(client):
    project_id = client.post(
        f"{settings.API_PREFIX}/videos",
        json={"prompt": "Create a 30-second documentary about Mount Everest."},
    ).json()["project_id"]
    client.post(f"{settings.API_PREFIX}/videos/{project_id}/script")

    render = client.post(f"{settings.API_PREFIX}/videos/{project_id}/render")
    assert render.status_code == 200
    assert render.json()["status"] == "COMPLETED"

    download = client.get(f"{settings.API_PREFIX}/videos/{project_id}/video")
    assert download.status_code == 200
    assert download.headers["content-type"] == "video/mp4"


def test_generate_runs_whole_pipeline(client):
    project_id = client.post(
        f"{settings.API_PREFIX}/videos",
        json={"prompt": "Create a 30-second documentary about Mount Everest."},
    ).json()["project_id"]

    response = client.post(f"{settings.API_PREFIX}/videos/{project_id}/generate")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "COMPLETED"
    assert body["title"] == "Everest"
    assert body["scenes"][0]["asset"] is not None
    assert body["scenes"][0]["voice"]["duration_seconds"] > 0
    assert body["subtitle_path"].endswith(".srt")
    assert body["video_path"].endswith(".mp4")


def test_agent_drives_project_to_completion(client):
    project_id = client.post(
        f"{settings.API_PREFIX}/videos",
        json={"prompt": "Create a 30-second documentary about Mount Everest."},
    ).json()["project_id"]

    response = client.post(f"{settings.API_PREFIX}/videos/{project_id}/agent")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "COMPLETED"
    assert body["video_path"].endswith(".mp4")


def test_agent_resumes_from_partial_progress(client):
    project_id = client.post(
        f"{settings.API_PREFIX}/videos",
        json={"prompt": "Create a 30-second documentary about Mount Everest."},
    ).json()["project_id"]
    # Advance one step manually, then let the agent finish the rest.
    client.post(f"{settings.API_PREFIX}/videos/{project_id}/script")

    response = client.post(f"{settings.API_PREFIX}/videos/{project_id}/agent")

    assert response.status_code == 200
    assert response.json()["status"] == "COMPLETED"


def test_download_before_render_returns_404(client):
    project_id = client.post(
        f"{settings.API_PREFIX}/videos",
        json={"prompt": "Create a 30-second documentary about Mount Everest."},
    ).json()["project_id"]

    response = client.get(f"{settings.API_PREFIX}/videos/{project_id}/video")

    assert response.status_code == 404


def test_short_prompt_is_rejected(client):
    response = client.post(
        f"{settings.API_PREFIX}/videos",
        json={"prompt": "too short"},
    )

    assert response.status_code == 422
