import wave

from app.providers.tts.base import TTSProvider


class FakeTTSProvider(TTSProvider):
    """Writes a short, valid silent WAV — so the NarrationTool's duration read and
    caching behave exactly as with real audio, but with no Piper install.
    """

    def __init__(self, duration_seconds: float = 0.5, framerate: int = 16000) -> None:
        self._duration = duration_seconds
        self._framerate = framerate
        self.calls: list[str] = []

    async def synthesize(self, text: str, output_path: str) -> None:
        self.calls.append(text)
        frame_count = int(self._duration * self._framerate)
        with wave.open(output_path, "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)  # 16-bit
            handle.setframerate(self._framerate)
            handle.writeframes(b"\x00\x00" * frame_count)  # silence
