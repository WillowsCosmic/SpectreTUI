"""Voice worker for LiveKit agent integration."""

import asyncio
import os
from typing import Optional

from livekit.agents import Agent, llm
from livekit.agents.voice import AgentSession


class VoiceWorker:
    """Worker that manages LiveKit voice agent."""

    def __init__(
        self,
        telemetry_queue: asyncio.Queue,
        voice_command_queue: asyncio.Queue,
    ):
        self._telemetry_queue = telemetry_queue
        self._voice_command_queue = voice_command_queue
        self.session: Optional[AgentSession] = None
        self.agent: Optional[Agent] = None
        self._running = False
        self._api_url = os.getenv("LIVEKIT_URL")
        self._api_key = os.getenv("LIVEKIT_API_KEY")
        self._api_secret = os.getenv("LIVEKIT_API_SECRET")
        self._retry_count = 0
        self._max_retries = 3

    async def start(self) -> None:
        """Start the voice worker."""
        self._running = True

        # Check for LiveKit configuration
        if not self._api_url:
            self._log_status("LIVEKIT_URL not set, operating in text-only mode")
            self._running = False
            return

        if not self._api_key:
            self._log_status("LIVEKIT_API_KEY not set, operating in text-only mode")
            self._running = False
            return

        # Initialize LiveKit agent
        try:
            self.agent = Agent(
                instructions="You are a helpful browser control assistant. Use browser commands to navigate, click, type, diagnose, export_test, and help.",
                model=llm.OpenAIModel(model="gpt-4"),
            )

            self.session = AgentSession(
                agent=self.agent,
                api_key=self._api_key,
                api_url=self._api_url,
            )

            # Set up callback for transcriptions
            self.session.on("transcription", self._on_transcription)
            self.session.on("session_ended", self._on_session_ended)

            # Connect to LiveKit
            await self.session.connect()
            self._log_status("Connected to LiveKit successfully")
            self._retry_count = 0
        except Exception as e:
            self._log_status(f"Failed to connect to LiveKit: {str(e)}")
            self._retry_count += 1
            if self._retry_count <= self._max_retries:
                await asyncio.sleep(5)
                await self.start()  # Retry
            else:
                self._running = False

    async def stop(self) -> None:
        """Stop the voice worker."""
        self._running = False
        if self.session:
            await self.session.disconnect()
            self.session = None

    async def _on_transcription(self, text: str) -> None:
        """Handle transcription events."""
        from ..ipc.models import VoiceCommand

        # Emit VoiceCommand to voice command queue
        voice_cmd = VoiceCommand(
            command_text=text,
            confidence=0.9,
        )
        try:
            await self._voice_command_queue.put(voice_cmd)
        except asyncio.QueueFull:
            # Queue full, drop oldest
            try:
                self._voice_command_queue.get_nowait()
                self._voice_command_queue.put_nowait(voice_cmd)
            except asyncio.QueueFull:
                pass

    async def _on_session_ended(self, event: dict) -> None:
        """Handle session ended events."""
        self._log_status("LiveKit session ended")
        self._retry_count += 1
        if self._retry_count <= self._max_retries:
            await asyncio.sleep(5)
            await self.start()  # Retry
        else:
            self._running = False

    def _log_status(self, message: str) -> None:
        """Log status to telemetry queue."""
        from ..ipc.models import SystemStatusEvent

        status_event = SystemStatusEvent(
            status=message,
            progress=min(self._retry_count / self._max_retries, 1.0),
            worker="voice_worker",
        )
        try:
            import asyncio

            asyncio.create_task(self._telemetry_queue.put(status_event))
        except Exception:
            pass

    def is_online(self) -> bool:
        """Check if voice worker is connected to LiveKit."""
        return self._running and self.session is not None
