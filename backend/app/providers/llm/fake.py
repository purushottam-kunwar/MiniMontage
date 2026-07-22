from collections.abc import Iterable

from app.providers.llm.base import LLMProvider


class FakeLLMProvider(LLMProvider):
    """Returns pre-scripted replies in order — the workhorse for testing tools.

    Because the real intelligence we write lives in the *tools* (prompting,
    parsing, validation, retry), we must be able to drive those paths with exact,
    repeatable model output — including deliberately broken output. A fake does
    that with no network and no API key. Extra calls repeat the last reply.
    """

    def __init__(self, replies: Iterable[str]) -> None:
        self._replies = list(replies)
        if not self._replies:
            raise ValueError("FakeLLMProvider needs at least one reply")
        self.calls: list[dict[str, str]] = []

    async def complete(self, *, system: str, user: str) -> str:
        self.calls.append({"system": system, "user": user})
        index = min(len(self.calls) - 1, len(self._replies) - 1)
        return self._replies[index]
