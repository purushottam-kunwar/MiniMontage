import hashlib
import os
from abc import ABC, abstractmethod
from urllib.parse import urlparse

import httpx

from app.models.asset import AssetKind


class Downloader(ABC):
    """The byte-fetching seam. Real code uses HTTP; tests use a fake."""

    @abstractmethod
    async def fetch(self, url: str) -> bytes:
        ...


class HttpxDownloader(Downloader):
    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def fetch(self, url: str) -> bytes:
        response = await self._client.get(url, follow_redirects=True)
        response.raise_for_status()
        return response.content


class FakeDownloader(Downloader):
    """Returns fixed bytes and records what it was asked to fetch."""

    def __init__(self, content: bytes = b"fake-bytes") -> None:
        self._content = content
        self.fetched: list[str] = []

    async def fetch(self, url: str) -> bytes:
        self.fetched.append(url)
        return self._content


class DownloadManager:
    """Downloads a URL to local storage, caching by a hash of the URL.

    Caching matters because the same stock image can back several scenes, and
    re-downloading wastes bandwidth and (for keyed providers) quota. The cache key
    is the URL hash, so an identical URL is fetched at most once. The Downloader is
    injected, which is what makes this class testable with zero network.
    """

    def __init__(self, storage_dir: str, downloader: Downloader) -> None:
        self._dir = storage_dir
        self._downloader = downloader
        os.makedirs(self._dir, exist_ok=True)

    async def download(self, url: str, kind: AssetKind) -> str:
        path = self._path_for(url, kind)
        if os.path.exists(path):
            return path  # cache hit
        data = await self._downloader.fetch(url)
        with open(path, "wb") as handle:
            handle.write(data)
        return path

    def _path_for(self, url: str, kind: AssetKind) -> str:
        extension = os.path.splitext(urlparse(url).path)[1]
        if not extension:
            extension = ".mp4" if kind is AssetKind.VIDEO else ".jpg"
        digest = hashlib.sha256(url.encode()).hexdigest()[:16]
        return os.path.join(self._dir, f"{digest}{extension}")
