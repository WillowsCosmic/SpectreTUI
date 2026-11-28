"""Unit tests for IPC event models."""

import pytest
from pydantic import ValidationError

from src.ipc.models import (
    BaseEvent,
    BrowserCommand,
    BrowserCommandType,
    EventType,
    SystemErrorEvent,
    SystemReadyEvent,
    SystemStatusEvent,
    TelemetryEvent,
    TelemetryEventType,
    TextCommand,
    VoiceCommand,
)


class TestEventType:
    """Test event type enum."""

    def test_event_type_enum_values(self):
        """Verify all event type enum values are correct."""
        assert EventType.VOICE_COMMAND == "voice_command"
        assert EventType.TEXT_COMMAND == "text_command"
        assert EventType.BROWSER_COMMAND == "browser_command"
        assert EventType.TELEMETRY == "telemetry"
        assert EventType.SYSTEM_READY == "system_ready"
        assert EventType.SYSTEM_ERROR == "system_error"
        assert EventType.SYSTEM_STATUS == "system_status"


class TestBaseEvent:
    """Test base event model."""

    def test_base_event_creation(self):
        """Test base event creation with all fields."""
        event = BaseEvent(event_type=EventType.VOICE_COMMAND)
        assert event.event_type == EventType.VOICE_COMMAND
        assert event.timestamp is not None
        assert event.source is None

    def test_base_event_with_source(self):
        """Test base event with source field."""
        event = BaseEvent(event_type=EventType.TELEMETRY, source="browser_worker")
        assert event.source == "browser_worker"

    def test_base_event_forbid_extra(self):
        """Test that base event forbids extra fields."""
        with pytest.raises(ValidationError):
            BaseEvent(event_type=EventType.VOICE_COMMAND, extra_field="should fail")


class TestVoiceCommand:
    """Test voice command model."""

    def test_voice_command_creation(self):
        """Test voice command creation."""
        vc = VoiceCommand(command_text="navigate to docs.python.org", confidence=0.95)
        assert vc.command_text == "navigate to docs.python.org"
        assert vc.confidence == 0.95
        assert vc.event_type == EventType.VOICE_COMMAND

    def test_voice_command_strips_whitespace(self):
        """Test that command text is stripped of whitespace."""
        vc = VoiceCommand(command_text="  navigate to example.com  ")
        assert vc.command_text == "navigate to example.com"

    def test_voice_command_min_length(self):
        """Test that empty command text is rejected."""
        with pytest.raises(ValidationError):
            VoiceCommand(command_text="")

    def test_voice_command_max_length(self):
        """Test that very long command text is rejected."""
        long_text = "x" * 1001
        with pytest.raises(ValidationError):
            VoiceCommand(command_text=long_text)

    def test_voice_command_confidence_bounds(self):
        """Test confidence bounds."""
        # Valid confidence values
        vc1 = VoiceCommand(command_text="test", confidence=0.0)
        vc2 = VoiceCommand(command_text="test", confidence=1.0)
        vc3 = VoiceCommand(command_text="test", confidence=0.5)

        assert vc1.confidence == 0.0
        assert vc2.confidence == 1.0
        assert vc3.confidence == 0.5

    def test_voice_command_invalid_confidence(self):
        """Test invalid confidence values are rejected."""
        with pytest.raises(ValidationError):
            VoiceCommand(command_text="test", confidence=-0.1)
        with pytest.raises(ValidationError):
            VoiceCommand(command_text="test", confidence=1.1)


class TestTextCommand:
    """Test text command model."""

    def test_text_command_creation(self):
        """Test text command creation."""
        tc = TextCommand(command_text="click #submit")
        assert tc.command_text == "click #submit"
        assert tc.event_type == EventType.TEXT_COMMAND

    def test_text_command_strips_whitespace(self):
        """Test that command text is stripped of whitespace."""
        tc = TextCommand(command_text="  click #submit  ")
        assert tc.command_text == "click #submit"

    def test_text_command_min_length(self):
        """Test that empty command text is rejected."""
        with pytest.raises(ValidationError):
            TextCommand(command_text="")


class TestBrowserCommandType:
    """Test browser command type enum."""

    def test_browser_command_type_enum(self):
        """Verify all browser command type enum values."""
        assert BrowserCommandType.NAVIGATE == "navigate"
        assert BrowserCommandType.CLICK == "click"
        assert BrowserCommandType.TYPE == "type"
        assert BrowserCommandType.SCROLL == "scroll"
        assert BrowserCommandType.EVALUATE == "evaluate"
        assert BrowserCommandType.GET_PAGE_INFO == "get_page_info"
        assert BrowserCommandType.DIAGNOSE == "diagnose"
        assert BrowserCommandType.EXPORT_TEST == "export_test"
        assert BrowserCommandType.EXORCISE == "exorcise"
        assert BrowserCommandType.HELP == "help"


class TestBrowserCommand:
    """Test browser command model."""

    def test_browser_command_navigate(self):
        """Test navigate browser command."""
        bc = BrowserCommand(
            command_type=BrowserCommandType.NAVIGATE,
            target_url="https://docs.python.org",
        )
        assert bc.command_type == BrowserCommandType.NAVIGATE
        assert bc.target_url == "https://docs.python.org"

    def test_browser_command_click(self):
        """Test click browser command."""
        bc = BrowserCommand(
            command_type=BrowserCommandType.CLICK, selector="#submit-button"
        )
        assert bc.command_type == BrowserCommandType.CLICK
        assert bc.selector == "#submit-button"

    def test_browser_command_type_text(self):
        """Test type browser command."""
        bc = BrowserCommand(
            command_type=BrowserCommandType.TYPE,
            selector="#email",
            text="user@example.com",
        )
        assert bc.command_type == BrowserCommandType.TYPE
        assert bc.selector == "#email"
        assert bc.text == "user@example.com"

    def test_browser_command_scroll(self):
        """Test scroll browser command."""
        bc = BrowserCommand(
            command_type=BrowserCommandType.SCROLL, x_offset=0, y_offset=500
        )
        assert bc.command_type == BrowserCommandType.SCROLL
        assert bc.x_offset == 0
        assert bc.y_offset == 500

    def test_browser_command_evaluate(self):
        """Test evaluate browser command."""
        bc = BrowserCommand(
            command_type=BrowserCommandType.EVALUATE, script="document.title"
        )
        assert bc.command_type == BrowserCommandType.EVALUATE
        assert bc.script == "document.title"

    def test_browser_command_diagnose(self):
        """Test diagnose browser command."""
        bc = BrowserCommand(command_type=BrowserCommandType.DIAGNOSE)
        assert bc.command_type == BrowserCommandType.DIAGNOSE

    def test_browser_command_export_test(self):
        """Test export_test browser command."""
        bc = BrowserCommand(command_type=BrowserCommandType.EXPORT_TEST)
        assert bc.command_type == BrowserCommandType.EXPORT_TEST

    def test_browser_command_exorcise(self):
        """Test exorcise browser command."""
        bc = BrowserCommand(command_type=BrowserCommandType.EXORCISE)
        assert bc.command_type == BrowserCommandType.EXORCISE

    def test_browser_command_help(self):
        """Test help browser command."""
        bc = BrowserCommand(command_type=BrowserCommandType.HELP)
        assert bc.command_type == BrowserCommandType.HELP

    def test_browser_command_serialization(self):
        """Test JSON serialization."""
        bc = BrowserCommand(
            command_type=BrowserCommandType.NAVIGATE, target_url="https://example.com"
        )
        json_str = bc.model_dump_json()
        assert "navigate" in json_str
        assert "https://example.com" in json_str

    def test_browser_command_deserialization(self):
        """Test JSON deserialization."""
        json_str = """
        {
            "event_type": "browser_command",
            "command_type": "click",
            "selector": "#submit"
        }
        """
        bc = BrowserCommand.model_validate_json(json_str)
        assert bc.command_type == BrowserCommandType.CLICK
        assert bc.selector == "#submit"


class TestTelemetryEventType:
    """Test telemetry event type enum."""

    def test_telemetry_event_type_enum(self):
        """Verify all telemetry event type enum values."""
        assert TelemetryEventType.NAVIGATION_START == "navigation_start"
        assert TelemetryEventType.NAVIGATION_COMPLETE == "navigation_complete"
        assert TelemetryEventType.ERROR == "error"
        assert TelemetryEventType.UPDATE == "update"
        assert TelemetryEventType.BROWSER_RESTART == "browser_restart"
        assert TelemetryEventType.SELECTOR_TIMEOUT == "selector_timeout"


class TestTelemetryEvent:
    """Test telemetry event model."""

    def test_telemetry_event_creation(self):
        """Test telemetry event creation."""
        te = TelemetryEvent(
            telemetry_type=TelemetryEventType.NAVIGATION_COMPLETE,
            message="Navigation to https://example.com completed",
            severity="info",
        )
        assert te.telemetry_type == TelemetryEventType.NAVIGATION_COMPLETE
        assert te.message == "Navigation to https://example.com completed"
        assert te.severity == "info"

    def test_telemetry_event_with_details(self):
        """Test telemetry event with details."""
        te = TelemetryEvent(
            telemetry_type=TelemetryEventType.UPDATE,
            message="Page loaded",
            details={"url": "https://example.com", "title": "Example"},
        )
        assert te.details["url"] == "https://example.com"
        assert te.details["title"] == "Example"

    def test_telemetry_event_selector_timeout(self):
        """Test selector_timeout telemetry event."""
        te = TelemetryEvent(
            telemetry_type=TelemetryEventType.SELECTOR_TIMEOUT,
            message="Selector #nonexistent timed out after 30s",
            severity="error",
            details={"selector": "#nonexistent", "timeout_ms": 30000},
        )
        assert te.telemetry_type == TelemetryEventType.SELECTOR_TIMEOUT
        assert te.severity == "error"
        assert te.details["selector"] == "#nonexistent"

    def test_telemetry_event_severity_values(self):
        """Test severity field values."""
        te_info = TelemetryEvent(
            telemetry_type=TelemetryEventType.UPDATE, message="test", severity="info"
        )
        te_warn = TelemetryEvent(
            telemetry_type=TelemetryEventType.UPDATE, message="test", severity="warn"
        )
        te_error = TelemetryEvent(
            telemetry_type=TelemetryEventType.UPDATE, message="test", severity="error"
        )

        assert te_info.severity == "info"
        assert te_warn.severity == "warn"
        assert te_error.severity == "error"

    def test_telemetry_event_default_severity(self):
        """Test default severity is info."""
        te = TelemetryEvent(telemetry_type=TelemetryEventType.UPDATE, message="test")
        assert te.severity == "info"


class TestSystemReadyEvent:
    """Test system ready event model."""

    def test_system_ready_event_creation(self):
        """Test system ready event creation."""
        event = SystemReadyEvent()
        assert event.event_type == EventType.SYSTEM_READY


class TestSystemErrorEvent:
    """Test system error event model."""

    def test_system_error_event_creation(self):
        """Test system error event creation."""
        event = SystemErrorEvent(
            error_type="ConnectionError",
            error_message="Failed to connect to LiveKit server",
            worker="voice_worker",
        )
        assert event.error_type == "ConnectionError"
        assert event.error_message == "Failed to connect to LiveKit server"
        assert event.worker == "voice_worker"


class TestSystemStatusEvent:
    """Test system status event model."""

    def test_system_status_event_creation(self):
        """Test system status event creation."""
        event = SystemStatusEvent(
            status="Initializing", progress=0.5, worker="browser_worker"
        )
        assert event.status == "Initializing"
        assert event.progress == 0.5
        assert event.worker == "browser_worker"

    def test_system_status_event_progress_bounds(self):
        """Test progress field bounds."""
        event1 = SystemStatusEvent(status="test", progress=0.0)
        event2 = SystemStatusEvent(status="test", progress=1.0)
        event3 = SystemStatusEvent(status="test", progress=0.25)

        assert event1.progress == 0.0
        assert event2.progress == 1.0
        assert event3.progress == 0.25

    def test_system_status_event_invalid_progress(self):
        """Test invalid progress values are rejected."""
        with pytest.raises(ValidationError):
            SystemStatusEvent(status="test", progress=-0.1)
        with pytest.raises(ValidationError):
            SystemStatusEvent(status="test", progress=1.1)
