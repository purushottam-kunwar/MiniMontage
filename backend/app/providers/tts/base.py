from abc import ABC, abstractmethod


class TTSProvider(ABC):
    """Text-to-speech seam: render text to a WAV file at ``output_path``.

    Deliberately narrow. It knows nothing about scenes, storage layout, or caching
    — those belong to the NarrationTool. This keeps Piper (and a test fake) freely
    interchangeable, exactly like the LLM and media provider seams.
    """

    @abstractmethod
    async def synthesize(self, text: str, output_path: str) -> None:
        """Write spoken audio for ``text`` as a WAV file to ``output_path``."""
