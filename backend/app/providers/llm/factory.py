from app.core.config import Settings
from app.providers.llm.base import LLMProvider
from app.providers.llm.fake import FakeLLMProvider
from app.providers.llm.litellm_provider import LiteLLMProvider

# A canned but schema-valid script, so the "fake" provider lets the whole pipeline
# run end-to-end with no key and no local model — ideal for demos and CI.
_SAMPLE_SCRIPT = (
    '{"title": "Sample Documentary", "total_duration_seconds": 20, "scenes": ['
    '{"description": "Opening wide shot", "narration": "Our story begins.", '
    '"keywords": ["intro", "landscape"], "duration_seconds": 10}, '
    '{"description": "Closing shot", "narration": "And so it ends.", '
    '"keywords": ["ending", "sunset"], "duration_seconds": 10}]}'
)

# Providers that speak to LiteLLM identically; only the key source differs.
_LITELLM_PROVIDERS = {"ollama", "gemini", "openrouter"}


def build_llm_provider(settings: Settings) -> LLMProvider:
    """Select the LLM provider from config — the Strategy pattern's selection point.

    The rest of the app depends only on the LLMProvider interface, so switching
    between local Ollama, Gemini's free tier, or a test fake is purely config.
    """
    provider = settings.LLM_PROVIDER.lower()

    if provider == "fake":
        return FakeLLMProvider([_SAMPLE_SCRIPT])

    if provider in _LITELLM_PROVIDERS:
        api_key = settings.GEMINI_API_KEY if provider == "gemini" else None
        return LiteLLMProvider(model=settings.LLM_MODEL, api_key=api_key)

    raise ValueError(f"Unknown LLM_PROVIDER: {settings.LLM_PROVIDER!r}")
