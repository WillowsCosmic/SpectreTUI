"""Main entry point for Kiroween Voice Browser."""

import asyncio
import sys
from contextlib import asynccontextmanager

from .browser.worker import BrowserWorker
from .ipc.bus import EventBus
from .tui.app import VoiceBrowserApp
from .voice.worker import VoiceWorker


@asynccontextmanager
async def create_event_bus():
    """Create and return an EventBus instance."""
    bus = EventBus()
    try:
        yield bus
    finally:
        # Clear queues
        while not bus.browser_command_queue.empty():
            try:
                bus.browser_command_queue.get_nowait()
            except asyncio.QueueEmpty:
                break
        while not bus.voice_command_queue.empty():
            try:
                bus.voice_command_queue.get_nowait()
            except asyncio.QueueEmpty:
                break
        while not bus.telemetry_queue.empty():
            try:
                bus.telemetry_queue.get_nowait()
            except asyncio.QueueEmpty:
                break
        while not bus.system_events_queue.empty():
            try:
                bus.system_events_queue.get_nowait()
            except asyncio.QueueEmpty:
                break


async def main() -> int:
    """Main entry point."""
    print("Starting Kiroween Voice Browser...")

    # Create event bus
    async with create_event_bus() as bus:
        # Create workers
        browser_worker = BrowserWorker(
            command_queue=bus.browser_command_queue,
            telemetry_queue=bus.telemetry_queue,
        )
        voice_worker = VoiceWorker(
            telemetry_queue=bus.telemetry_queue,
            voice_command_queue=bus.voice_command_queue,
        )

        # Create TUI app with event bus access
        app = VoiceBrowserApp(
            event_bus=bus,
            command_queue=bus.browser_command_queue,
            telemetry_queue=bus.telemetry_queue,
        )

        # Start workers
        await browser_worker.start()
        await voice_worker.start()

        # Emit system ready event
        from .ipc.models import SystemReadyEvent, SystemStatusEvent

        ready_event = SystemReadyEvent()
        await bus.system_events_queue.put(ready_event)

        # Emit system status
        status_event = SystemStatusEvent(
            status="Workers initialized",
            progress=1.0,
            worker="main",
        )
        await bus.system_events_queue.put(status_event)

        print("All workers initialized. Starting TUI...")
        print("Press Ctrl+C to quit")

        # Run TUI app
        try:
            await app.run_async()
        except KeyboardInterrupt:
            pass

    # Graceful shutdown
    print("\nShutting down...")
    await browser_worker.stop()
    await voice_worker.stop()

    print("Goodbye!")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        print("\nInterrupted by user")
        sys.exit(1)
