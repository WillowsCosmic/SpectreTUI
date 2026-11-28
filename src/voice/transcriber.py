"""Transcription adapter for voice worker."""

from typing import Optional

from livekit.agents import stt


class TranscriptionAdapter:
    """Adapter for speech-to-text functionality."""

    def __init__(self, stt_provider: Optional[stt.STT] = None):
        self.stt = stt_provider
        self._listening = False

    async def start_listening(self):
        """Start listening for speech."""
        self._listening = True

    async def stop_listening(self):
        """Stop listening for speech."""
        self._listening = False

    async def transcribe(self, audio_data: bytes) -> str:
        """Transcribe audio data to text."""
        if self.stt:
            return await self.stt.transcribe(audio_data)
        return ""

    @property
    def is_listening(self) -> bool:
        """Check if listening is active."""
        return self._listening
