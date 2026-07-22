from app.media.download import DownloadManager
from app.models.asset import Asset
from app.models.script import Scene
from app.providers.media.base import MediaProvider


class MediaTool:
    """Finds and downloads one asset for a scene, composing the two media seams.

    Returns None when the provider finds no match — a scene without media is a
    tolerable partial result, not a failure. A genuine error (network, disk) is
    allowed to propagate so the service can mark the project FAILED.
    """

    def __init__(self, provider: MediaProvider, downloader: DownloadManager) -> None:
        self._provider = provider
        self._downloader = downloader

    async def fetch_for_scene(self, scene: Scene, subject: str | None = None) -> Asset | None:
        # Try specific → broad. Wikimedia ANDs every word, so a specific query
        # ("Mount Everest climbing summit") often has zero hits; the subject alone
        # is the guaranteed-on-topic fallback.
        result = None
        for query in self._queries_for(scene, subject):
            result = await self._provider.search(query)
            if result is not None:
                break
        if result is None:
            return None

        local_path = await self._downloader.download(result.url, result.kind)
        return Asset(
            kind=result.kind,
            source_url=result.url,
            provider=result.provider,
            local_path=local_path,
        )

    @staticmethod
    def _queries_for(scene: Scene, subject: str | None = None) -> list[str]:
        # The first few keywords are the strongest search signal; fall back to the
        # scene description if keywords are somehow empty.
        primary = " ".join(scene.keywords[:3]) or scene.description
        # Anchor with the video's subject: LLMs emit generic keywords like
        # "climbing, adventure" — without "Mount Everest" in the query the search
        # returns unrelated images.
        if subject and subject.lower() not in primary.lower():
            primary = f"{subject} {primary}"

        queries = [primary]
        if subject and subject != primary:
            queries.append(subject)
        return queries
