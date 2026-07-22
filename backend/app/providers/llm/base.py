from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """A deliberately dumb text-in / text-out seam over any chat LLM.

    It knows nothing about scripts, scenes, or JSON — that domain logic lives in
    the tools that use it. Keeping providers ignorant is what makes Gemini, Ollama,
    OpenRouter, and a test fake freely interchangeable behind one interface.
    """

    @abstractmethod
    async def complete(self, *, system: str, user: str) -> str:
        """Return the model's raw text reply to a system + user message."""
