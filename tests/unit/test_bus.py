"""Unit tests for EventBus and CommandParser."""

import asyncio

import pytest

from src.ipc.bus import CommandParser, EventBus
from src.ipc.models import (
    BrowserCommand,
    BrowserCommandType,
    SystemReadyEvent,
    TelemetryEvent,
    TelemetryEventType,
    VoiceCommand,
)


class TestEventBus:
    """Test EventBus class."""

    @pytest.fixture
    def event_bus(self):
        """Create a new EventBus instance."""
        return EventBus()

    def test_browser_command_queue(self, event_bus):
        """Test browser command queue property."""
        assert isinstance(event_bus.browser_command_queue, asyncio.Queue)
        assert event_bus.browser_command_queue.maxsize == 100

    def test_voice_command_queue(self, event_bus):
        """Test voice command queue property."""
        assert isinstance(event_bus.voice_command_queue, asyncio.Queue)
        assert event_bus.voice_command_queue.maxsize == 100

    def test_telemetry_queue(self, event_bus):
        """Test telemetry queue property."""
        assert isinstance(event_bus.telemetry_queue, asyncio.Queue)
        assert event_bus.telemetry_queue.maxsize == 100

    def test_system_events_queue(self, event_bus):
        """Test system events queue property."""
        assert isinstance(event_bus.system_events_queue, asyncio.Queue)
        assert event_bus.system_events_queue.maxsize == 100

    @pytest.mark.asyncio
    async def test_send_browser_command_success(self, event_bus):
        """Test successful browser command sending."""
        command = BrowserCommand(command_type=BrowserCommandType.NAVIGATE)
        result = await event_bus.send_browser_command(command)

        assert result is True
        assert event_bus.browser_command_queue.qsize() == 1

    @pytest.mark.asyncio
    async def test_send_voice_command_success(self, event_bus):
        """Test successful voice command sending."""
        command = VoiceCommand(command_text="navigate to example.com")
        result = await event_bus.send_voice_command(command)

        assert result is True
        assert event_bus.voice_command_queue.qsize() == 1

    @pytest.mark.asyncio
    async def test_send_telemetry_success(self, event_bus):
        """Test successful telemetry sending."""
        event = TelemetryEvent(
            telemetry_type=TelemetryEventType.NAVIGATION_COMPLETE, message="test"
        )
        result = await event_bus.send_telemetry(event)

        assert result is True
        assert event_bus.telemetry_queue.qsize() == 1

    @pytest.mark.asyncio
    async def test_send_system_event_success(self, event_bus):
        """Test successful system event sending."""
        event = SystemReadyEvent()
        result = await event_bus.send_system_event(event)

        assert result is True
        assert event_bus.system_events_queue.qsize() == 1

    @pytest.mark.asyncio
    async def test_queue_overflow_handling(self, event_bus):
        """Test queue overflow handling (drop oldest)."""
        # Fill browser command queue
        for _ in range(100):
            command = BrowserCommand(command_type=BrowserCommandType.NAVIGATE)
            await event_bus.send_browser_command(command)

        assert event_bus.browser_command_queue.qsize() == 100

        # Add one more - should drop oldest
        command = BrowserCommand(command_type=BrowserCommandType.CLICK)
        result = await event_bus.send_browser_command(command)

        assert result is True
        assert event_bus.browser_command_queue.qsize() == 100

        # Queue should now contain new command at end, oldest dropped
        # Verify by checking that we can get a CLICK command after 100 navigates
        # Actually, the behavior is: drop oldest, add new at end
        # So after 100 navigates + 1 click, queue contains items 2-100 (navigate) + click
        # The first item should be navigate (item 2), last should be click

        # Get all items and verify
        items = []
        while not event_bus.browser_command_queue.empty():
            items.append(await event_bus.browser_command_queue.get())

        assert len(items) == 100
        assert items[-1].command_type == BrowserCommandType.CLICK  # Last item is new
        assert (
            items[0].command_type == BrowserCommandType.NAVIGATE
        )  # First item is original item 2


class TestCommandParser:
    """Test CommandParser class."""

    @pytest.fixture
    def parser(self):
        """Create a new CommandParser instance."""
        return CommandParser()

    def test_parse_navigate(self, parser):
        """Test parsing navigate command."""
        intent, params = parser.parse("navigate to docs.python.org")

        assert intent == "navigate"
        assert params["target_url"] == "https://docs.python.org"

    def test_parse_navigate_with_http(self, parser):
        """Test parsing navigate command with http://."""
        intent, params = parser.parse("go to https://example.com")

        assert intent == "navigate"
        assert params["target_url"] == "https://example.com"

    def test_parse_navigate_variations(self, parser):
        """Test navigate command variations."""
        tests = [
            "visit example.com",
            "open docs.python.org",
            "load https://test.com",
        ]

        for text in tests:
            intent, params = parser.parse(text)
            assert intent == "navigate"
            assert "target_url" in params

    def test_parse_click(self, parser):
        """Test parsing click command."""
        intent, params = parser.parse("click #submit")

        assert intent == "click"
        assert params["selector"] == "#submit"

    def test_parse_click_with_class(self, parser):
        """Test parsing click command with class selector."""
        intent, params = parser.parse("click .nav-link.active")

        assert intent == "click"
        assert params["selector"] == ".nav-link.active"

    def test_parse_click_variations(self, parser):
        """Test click command variations."""
        tests = [
            "press #button",
            "hit .submit-btn",
            "select #link",
        ]

        for text in tests:
            intent, params = parser.parse(text)
            assert intent == "click"
            assert "selector" in params

    def test_parse_type(self, parser):
        """Test parsing type command."""
        intent, params = parser.parse("type username into #email")

        assert intent == "type"
        assert params["selector"] == "#email"
        assert params["text"] == "username"

    def test_parse_type_variations(self, parser):
        """Test type command variations."""
        tests = [
            "enter password in #secret",
            "input search query into input[name=q]",
            "fill #name with John",
        ]

        for text in tests:
            intent, params = parser.parse(text)
            assert intent == "type"
            assert "selector" in params
            assert "text" in params

    def test_parse_diagnose(self, parser):
        """Test parsing diagnose command."""
        intent, params = parser.parse("diagnose")

        assert intent == "diagnose"
        assert params == {}

    def test_parse_diagnose_variations(self, parser):
        """Test diagnose command variations."""
        tests = [
            "status",
            "what is this",
            "info",
            "report",
        ]

        for text in tests:
            intent, params = parser.parse(text)
            assert intent == "diagnose"
            assert params == {}

    def test_parse_export_test(self, parser):
        """Test parsing export_test command."""
        intent, params = parser.parse("export test data")

        assert intent == "export_test"
        assert params == {}

    def test_parse_export_test_variations(self, parser):
        """Test export_test command variations."""
        tests = [
            "export test",
            "dump",
            "snapshot",
        ]

        for text in tests:
            intent, params = parser.parse(text)
            assert intent == "export_test"
            assert params == {}

    def test_parse_help(self, parser):
        """Test parsing help command."""
        intent, params = parser.parse("help")

        assert intent == "help"
        assert params == {}

    def test_parse_help_variations(self, parser):
        """Test help command variations."""
        tests = [
            "help",
            "commands",
            "available commands",
        ]

        for text in tests:
            intent, params = parser.parse(text)
            assert intent == "help"
            assert params == {}

    def test_parse_unknown_command(self, parser):
        """Test that unknown command raises ValueError."""
        with pytest.raises(ValueError, match="Unknown command"):
            parser.parse("unknown command")

    def test_navigate_without_url(self, parser):
        """Test that navigate without URL raises ValueError."""
        with pytest.raises(ValueError, match="requires a URL"):
            parser.parse("navigate")

    def test_click_without_selector(self, parser):
        """Test that click without selector raises ValueError."""
        with pytest.raises(ValueError, match="requires a CSS selector"):
            parser.parse("click")

    def test_type_without_selector(self, parser):
        """Test that type without selector raises ValueError."""
        with pytest.raises(ValueError, match="requires a CSS selector"):
            parser.parse("type")

    def test_validate_selector_valid(self, parser):
        """Test valid selector validation."""
        assert parser.validate_selector("#id") is True
        assert parser.validate_selector(".class") is True
        assert parser.validate_selector("div") is True
        assert parser.validate_selector("#id.class") is True
        assert parser.validate_selector("input[type=text]") is True

    def test_validate_selector_invalid(self, parser):
        """Test invalid selector validation."""
        assert parser.validate_selector("") is False
        assert parser.validate_selector("123invalid") is False
