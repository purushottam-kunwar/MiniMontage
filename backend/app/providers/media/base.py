from abc import ABC, abstractmethod

from app.models.asset import MediaResult


class MediaProvider(ABC):
    """Finds a stock media candidate for a text query. Nothing else.

    It does not download, cache, or touch disk — that is the DownloadManager's job.
    Keeping search and fetch as separate seams means a "no results" miss and a
    network failure are handled independently, and each is swappable and testable.
    """

    @abstractmethod
    async def search(self, query: str) -> MediaResult | None:
        """Return the best candidate for the query, or None if nothing matched."""
