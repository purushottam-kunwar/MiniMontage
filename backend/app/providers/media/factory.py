import httpx

from app.core.config import Settings
from app.media.download import (
    DownloadManager,
    Downloader,
    FakeDownloader,
    HttpxDownloader,
)
from app.providers.media.base import MediaProvider
from app.providers.media.fake import FakeMediaProvider, sample_result
from app.providers.media.wikimedia import WikimediaProvider
from app.tools.media_tool import MediaTool


def build_media_tool(settings: Settings, client: httpx.AsyncClient) -> MediaTool:
    """Assemble a fully-wired MediaTool from config — the media Composition helper.

    Provider and downloader are chosen together so the ``fake`` mode is coherent:
    a fake provider paired with a fake downloader runs the whole media step with
    no network at all. Real modes share the app's single httpx client.
    """
    provider: MediaProvider
    downloader: Downloader

    if settings.MEDIA_PROVIDER.lower() == "fake":
        provider = FakeMediaProvider(sample_result())
        downloader = FakeDownloader()
    elif settings.MEDIA_PROVIDER.lower() == "wikimedia":
        provider = WikimediaProvider(client)
        downloader = HttpxDownloader(client)
    else:
        raise ValueError(f"Unknown MEDIA_PROVIDER: {settings.MEDIA_PROVIDER!r}")

    return MediaTool(provider, DownloadManager(settings.STORAGE_DIR, downloader))
