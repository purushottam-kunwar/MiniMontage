from app.models.asset import AssetKind, MediaResult
from app.providers.media.base import MediaProvider


class FakeMediaProvider(MediaProvider):
    """Returns a canned result (or None) so tools can be tested without a network.

    Pass ``result=None`` to exercise the 'no match' path.
    """

    def __init__(self, result: MediaResult | None = None) -> None:
        self._result = result
        self.queries: list[str] = []

    async def search(self, query: str) -> MediaResult | None:
        self.queries.append(query)
        return self._result


def sample_result() -> MediaResult:
    return MediaResult(
        kind=AssetKind.IMAGE,
        url="https://example.test/mountain.jpg",
        provider="fake",
        source_page="File:Mountain.jpg",
    )
