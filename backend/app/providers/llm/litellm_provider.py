import litellm

from app.providers.llm.base import LLMProvider


class LiteLLMProvider(LLMProvider):
    """Real provider. LiteLLM gives one API over Gemini, Ollama, OpenRouter, etc.

    The concrete model (e.g. ``gemini/gemini-1.5-flash``) and key are fixed at
    construction, so callers never pass provider-specific details. Swapping vendors
    is a config change in the Composition Root, nothing more.
    """

    def __init__(self, model: str, api_key: str | None = None) -> None:
        self._model = model
        self._api_key = api_key or None

    async def complete(self, *, system: str, user: str) -> str:
        response = await litellm.acompletion(
            model=self._model,
            api_key=self._api_key,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return response.choices[0].message.content or ""
