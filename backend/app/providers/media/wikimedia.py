import httpx

from app.models.asset import AssetKind, MediaResult
from app.providers.media.base import MediaProvider


class WikimediaProvider(MediaProvider):
    """Wikimedia Commons — free stock imagery with NO API key required.

    This is the free-first default. It uses the MediaWiki search API to find a
    file in the File namespace (6) and returns its direct URL. Wikimedia asks all
    clients to send a descriptive User-Agent, which we do.
    """

    _ENDPOINT = "https://commons.wikimedia.org/w/api.php"
    _USER_AGENT = "MiniMontage/0.1 (educational; https://github.com/)"

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def search(self, query: str) -> MediaResult | None:
        params = {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrsearch": f"filetype:bitmap {query}",
            "gsrnamespace": "6",
            "gsrlimit": "1",
            "prop": "imageinfo",
            "iiprop": "url|mime",
        }
        response = await self._client.get(
            self._ENDPOINT,
            params=params,
            headers={"User-Agent": self._USER_AGENT},
        )
        response.raise_for_status()

        pages = response.json().get("query", {}).get("pages", {})
        for page in pages.values():
            info = (page.get("imageinfo") or [{}])[0]
            url = info.get("url")
            mime = info.get("mime", "")
            if url and mime.startswith("image/"):
                return MediaResult(
                    kind=AssetKind.IMAGE,
                    url=url,
                    provider="wikimedia",
                    source_page=page.get("title"),
                )
        return None
