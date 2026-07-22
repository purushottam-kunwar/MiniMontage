import contextlib
import hashlib
import os
import wave

from app.models.asset import AudioAsset
from app.providers.tts.base import TTSProvider


class NarrationTool:
    """Turns a line of narration into a cached AudioAsset with a measured duration.

    Caching key is the text hash: identical narration is synthesized once. The
    duration is read from the WAV header with the stdlib ``wave`` module — no
    ffmpeg needed — because that number drives subtitle timing (Phase 5) and
    audio/visual sync (Phase 6).
    """

    def __init__(self, tts: TTSProvider, storage_dir: str) -> None:
        self._tts = tts
        self._dir = storage_dir
        os.makedirs(self._dir, exist_ok=True)

    async def narrate(self, text: str) -> AudioAsset:
        path = self._path_for(text)
        if not os.path.exists(path):  # cache miss
            await self._tts.synthesize(text, path)
        return AudioAsset(local_path=path, duration_seconds=_wav_duration(path))

    def _path_for(self, text: str) -> str:
        digest = hashlib.sha256(text.encode()).hexdigest()[:16]
        return os.path.join(self._dir, f"{digest}.wav")


def _wav_duration(path: str) -> float:
    with contextlib.closing(wave.open(path, "rb")) as handle:
        return handle.getnframes() / float(handle.getframerate())
