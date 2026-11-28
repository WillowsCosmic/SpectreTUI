"""Integration tests for worker interaction via event bus."""

import pytest

from src.ipc.bus import EventBus
from src.ipc.models import (
    BrowserCommand,
    BrowserCommandType,
    TelemetryEvent,
    TelemetryEventType,
    VoiceCommand,
)


@pytest.mark.asyncio
async def test_event_bus_communication():
    """Test that workers can communicate via the event bus."""
    bus = EventBus()

    # Queue sizes
    assert bus.browser_command_queue.maxsize == 100
    assert bus.voice_command_queue.maxsize == 100
    assert bus.telemetry_queue.maxsize == 100
    assert bus.system_events_queue.maxsize == 100


@pytest.mark.asyncio
async def test_browser_command_flow():
    """Test browser command flow through event bus."""
    bus = EventBus()

    # Send a browser command
    cmd = BrowserCommand(
        command_type=BrowserCommandType.NAVIGATE,
        target_url="https://example.com",
    )
    result = await bus.send_browser_command(cmd)
    assert result is True

    # Get the command from queue
    received = await bus.browser_command_queue.get()
    assert received.command_type == BrowserCommandType.NAVIGATE
    assert received.target_url == "https://example.com"


@pytest.mark.asyncio
async def test_voice_command_flow():
    """Test voice command flow through event bus."""
    bus = EventBus()

    # Send a voice command
    cmd = VoiceCommand(
        command_text="navigate to docs.python.org",
        confidence=0.95,
    )
    result = await bus.send_voice_command(cmd)
    assert result is True

    # Get the command from queue
    received = await bus.voice_command_queue.get()
    assert received.command_text == "navigate to docs.python.org"
    assert received.confidence == 0.95


@pytest.mark.asyncio
async def test_telemetry_flow():
    """Test telemetry event flow through event bus."""
    bus = EventBus()

    # Send a telemetry event
    event = TelemetryEvent(
        telemetry_type=TelemetryEventType.UPDATE,
        message="Test message",
        severity="info",
    )
    result = await bus.send_telemetry(event)
    assert result is True

    # Get the event from queue
    received = await bus.telemetry_queue.get()
    assert received.message == "Test message"
    assert received.severity == "info"


@pytest.mark.asyncio
async def test_system_event_flow():
    """Test system event flow through event bus."""
    bus = EventBus()

    # Send a system event
    from src.ipc.models import SystemReadyEvent

    event = SystemReadyEvent()
    result = await bus.send_system_event(event)
    assert result is True

    # Get the event from queue
    received = await bus.system_events_queue.get()
    assert received.event_type.value == "system_ready"


@pytest.mark.asyncio
async def test_queue_overflow_handling():
    """Test that queue overflow properly handles the drop-oldest strategy."""
    bus = EventBus()

    # Fill browser command queue
    for _ in range(100):
        cmd = BrowserCommand(command_type=BrowserCommandType.NAVIGATE)
        await bus.send_browser_command(cmd)

    assert bus.browser_command_queue.qsize() == 100

    # Add one more - should drop oldest
    cmd = BrowserCommand(command_type=BrowserCommandType.CLICK)
    result = await bus.send_browser_command(cmd)
    assert result is True
    assert bus.browser_command_queue.qsize() == 100

    # Verify queue contains the new command
    items = []
    while not bus.browser_command_queue.empty():
        items.append(await bus.browser_command_queue.get())

    assert len(items) == 100
    assert items[-1].command_type == BrowserCommandType.CLICK


@pytest.mark.asyncio
async def test_json_serialization():
    """Test JSON serialization/deserialization of events."""
    from src.ipc.bus import EventBus

    bus = EventBus()

    # Test BrowserCommand
    cmd = BrowserCommand(
        command_type=BrowserCommandType.DIAGNOSE,
    )
    json_str = EventBus.serialize(cmd)
    deserialized = EventBus.deserialize(json_str)
    assert deserialized.command_type == BrowserCommandType.DIAGNOSE

    # Test VoiceCommand
    vc = VoiceCommand(command_text="test command", confidence=0.8)
    json_str = EventBus.serialize(vc)
    deserialized = EventBus.deserialize(json_str)
    assert deserialized.command_text == "test command"

    # Test TelemetryEvent
    te = TelemetryEvent(
        telemetry_type=TelemetryEventType.SELECTOR_TIMEOUT,
        message="Test timeout",
        severity="error",
        details={"selector": "#test", "timeout_ms": 30000},
    )
    json_str = EventBus.serialize(te)
    deserialized = EventBus.deserialize(json_str)
    assert deserialized.telemetry_type == TelemetryEventType.SELECTOR_TIMEOUT
    assert deserialized.details["selector"] == "#test"
