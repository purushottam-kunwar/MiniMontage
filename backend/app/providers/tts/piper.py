import asyncio

from app.exceptions import NarrationError
from app.providers.tts.base import TTSProvider


class PiperTTSProvider(TTSProvider):
    """Real narration via the local Piper binary — free, offline, no API key.

    Piper reads text on stdin and writes a WAV to ``--output_file``. We invoke it
    as a subprocess so the heavy native work never blocks in-process. A voice model
    (``.onnx`` + ``.onnx.json``) must be downloaded and its path set in config.
    """

    def __init__(self, model_path: str, executable: str = "piper") -> None:
        if not model_path:
            raise ValueError("PIPER_MODEL must be set to use the piper TTS provider")
        self._model_path = model_path
        self._executable = executable

    async def synthesize(self, text: str, output_path: str) -> None:
        process = await asyncio.create_subprocess_exec(
            self._executable,
            "--model",
            self._model_path,
            "--output_file",
            output_path,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate(text.encode())
        if process.returncode != 0:
            raise NarrationError(
                f"piper exited with code {process.returncode}: {stderr.decode().strip()}"
            )
