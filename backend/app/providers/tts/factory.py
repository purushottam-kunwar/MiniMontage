from app.core.config import Settings
from app.providers.tts.base import TTSProvider
from app.providers.tts.fake import FakeTTSProvider
from app.providers.tts.piper import PiperTTSProvider
from app.tools.narration_tool import NarrationTool


def build_narration_tool(settings: Settings) -> NarrationTool:
    """Assemble a NarrationTool from config — the narration Composition helper.

    ``TTS_PROVIDER=fake`` yields silent WAVs so the whole narration step runs with
    no Piper install; ``piper`` (default) uses the local binary + voice model.
    """
    provider = settings.TTS_PROVIDER.lower()

    tts: TTSProvider
    if provider == "fake":
        tts = FakeTTSProvider()
    elif provider == "piper":
        tts = PiperTTSProvider(
            model_path=settings.PIPER_MODEL,
            executable=settings.PIPER_EXECUTABLE,
        )
    else:
        raise ValueError(f"Unknown TTS_PROVIDER: {settings.TTS_PROVIDER!r}")

    return NarrationTool(tts, settings.STORAGE_DIR)
