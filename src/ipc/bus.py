"""Event bus for inter-worker communication via async queues."""

import asyncio
import json
from collections.abc import Mapping
from typing import Any, Dict, Optional

from .models import (
    BaseEvent,
    BrowserCommand,
    EventType,
    SystemErrorEvent,
    SystemReadyEvent,
    SystemStatusEvent,
    TelemetryEvent,
    TextCommand,
    VoiceCommand,
)


class EventBus:
    """Queue-based event bus for inter-worker communication."""

    def __init__(self) -> None:
        # Command queues (TUI -> Workers)
        self._browser_commands: asyncio.Queue[BrowserCommand] = asyncio.Queue(
            maxsize=100
        )
        self._voice_commands: asyncio.Queue[VoiceCommand] = asyncio.Queue(maxsize=100)

        # Telemetry queue (Browser -> Voice/TUI)
        self._telemetry_events: asyncio.Queue[TelemetryEvent] = asyncio.Queue(
            maxsize=100
        )

        # System events queue
        self._system_events: asyncio.Queue[BaseEvent] = asyncio.Queue(maxsize=100)

    @property
    def browser_command_queue(self) -> asyncio.Queue[BrowserCommand]:
        """Queue for browser commands."""
        return self._browser_commands

    @property
    def voice_command_queue(self) -> asyncio.Queue[VoiceCommand]:
        """Queue for voice commands."""
        return self._voice_commands

    @property
    def telemetry_queue(self) -> asyncio.Queue[TelemetryEvent]:
        """Queue for telemetry events."""
        return self._telemetry_events

    @property
    def system_events_queue(self) -> asyncio.Queue[BaseEvent]:
        """Queue for system events."""
        return self._system_events

    # Queue management methods

    async def send_browser_command(self, command: BrowserCommand) -> bool:
        """Send a command to browser worker.

        Args:
            command: BrowserCommand to send

        Returns:
            True if successful, False if queue is full
        """
        try:
            self._browser_commands.put_nowait(command)
            return True
        except asyncio.QueueFull:
            # Queue full, drop oldest and add new
            try:
                self._browser_commands.get_nowait()
                self._browser_commands.put_nowait(command)
                return True
            except asyncio.QueueFull:
                return False

    async def send_voice_command(self, command: VoiceCommand) -> bool:
        """Send a command to voice worker.

        Args:
            command: VoiceCommand to send

        Returns:
            True if successful, False if queue is full
        """
        try:
            self._voice_commands.put_nowait(command)
            return True
        except asyncio.QueueFull:
            # Queue full, drop oldest and add new
            try:
                self._voice_commands.get_nowait()
                self._voice_commands.put_nowait(command)
                return True
            except asyncio.QueueFull:
                return False

    async def send_telemetry(self, event: TelemetryEvent) -> bool:
        """Send a telemetry event.

        Args:
            event: TelemetryEvent to send

        Returns:
            True if successful, False if queue is full
        """
        try:
            self._telemetry_events.put_nowait(event)
            return True
        except asyncio.QueueFull:
            # Queue full, drop oldest and add new
            try:
                self._telemetry_events.get_nowait()
                self._telemetry_events.put_nowait(event)
                return True
            except asyncio.QueueFull:
                return False

    async def send_system_event(self, event: BaseEvent) -> bool:
        """Send a system event (ready, error, status).

        Args:
            event: System event to send

        Returns:
            True if successful, False if queue is full
        """
        try:
            self._system_events.put_nowait(event)
            return True
        except asyncio.QueueFull:
            return False

    # Validation methods

    @staticmethod
    def validate_event(event: BaseEvent) -> bool:
        """Validate an event against its Pydantic schema.

        Args:
            event: Event to validate

        Returns:
            True if valid, raises exception if invalid
        """
        event.model_validate(event)
        return True

    # Serialization methods

    @staticmethod
    def serialize(event: BaseEvent) -> str:
        """Serialize an event to JSON.

        Args:
            event: Event to serialize

        Returns:
            JSON string representation
        """
        return event.model_dump_json()

    @classmethod
    def deserialize(cls, json_str: str) -> BaseEvent:
        """Deserialize JSON to an event.

        Args:
            json_str: JSON string to deserialize

        Returns:
            Deserialized BaseEvent

        Raises:
            ValidationError: If JSON doesn't match any event schema
        """
        data: Dict[str, Any] = json.loads(json_str)
        event_type = data.get("event_type")

        # Route to appropriate model based on event_type
        if event_type == EventType.VOICE_COMMAND:
            return VoiceCommand.model_validate(data)
        elif event_type == EventType.TEXT_COMMAND:
            return TextCommand.model_validate(data)
        elif event_type == EventType.BROWSER_COMMAND:
            return BrowserCommand.model_validate(data)
        elif event_type == EventType.TELEMETRY:
            return TelemetryEvent.model_validate(data)
        elif event_type == EventType.SYSTEM_READY:
            return SystemReadyEvent.model_validate(data)
        elif event_type == EventType.SYSTEM_ERROR:
            return SystemErrorEvent.model_validate(data)
        elif event_type == EventType.SYSTEM_STATUS:
            return SystemStatusEvent.model_validate(data)
        else:
            raise ValueError(f"Unknown event type: {event_type}")


class CommandParser:
    """Parser for natural language commands to determine intent."""

    # Command mappings - order matters for matching
    NAVIGATE_COMMANDS = ["navigate", "go to", "visit", "open", "load"]
    CLICK_COMMANDS = ["click", "press", "hit", "select"]
    TYPE_COMMANDS = ["type", "enter", "input", "fill", "write"]
    DIAGNOSE_COMMANDS = ["diagnose", "status", "what is this", "info", "report"]
    EXPORT_TEST_COMMANDS = [
        "export test",
        "export_test",
        "export test data",
        "dump",
        "snapshot",
    ]
    DIAGNOSE_COMMANDS = ["diagnose", "status", "what is this", "info", "report"]
    EXORCISE_COMMANDS = ["exorcise", "exorcise blocker", "neutralize blocker"]
    HELP_COMMANDS = ["help", "commands", "available commands"]

    def __init__(self) -> None:
        self._commands: Mapping[str, list[str]] = {
            "navigate": self.NAVIGATE_COMMANDS,
            "click": self.CLICK_COMMANDS,
            "type": self.TYPE_COMMANDS,
            "diagnose": self.DIAGNOSE_COMMANDS,
            "export_test": self.EXPORT_TEST_COMMANDS,
            "exorcise": self.EXORCISE_COMMANDS,
            "help": self.HELP_COMMANDS,
        }

    def parse(self, command_text: str) -> tuple[str, dict[str, str]]:
        """Parse natural language command to determine intent and parameters.

        Args:
            command_text: Raw command text from user

        Returns:
            Tuple of (intent, parameters)
            intent: One of "navigate", "click", "type", "diagnose", "export_test", "exorcise", "help"
            parameters: Dict of parsed parameters

        Raises:
            ValueError: If command cannot be parsed
        """
        text = command_text.strip().lower()

        # Check for help command (exact match for simple commands)
        for cmd in self.HELP_COMMANDS:
            if text == cmd or cmd in text:
                return "help", {}

        # Check for diagnose command
        for cmd in self.DIAGNOSE_COMMANDS:
            if text == cmd or cmd in text:
                return "diagnose", {}

        # Check for exorcise command (must be checked before diagnose)
        for cmd in self.EXORCISE_COMMANDS:
            if cmd in text:
                return "exorcise", {}

        # Check for export_test command
        for cmd in self.EXPORT_TEST_COMMANDS:
            if cmd in text:
                return "export_test", {}

        # Check for navigate command
        for cmd in self.NAVIGATE_COMMANDS:
            if cmd in text:
                url = self._extract_url(text)
                if url:
                    return "navigate", {"target_url": url}
                else:
                    raise ValueError("Navigate command requires a URL")

        # Check for click command
        for cmd in self.CLICK_COMMANDS:
            if cmd in text:
                selector = self._extract_selector(text)
                if selector:
                    return "click", {"selector": selector}
                else:
                    raise ValueError("Click command requires a CSS selector")

        # Check for type command
        for cmd in self.TYPE_COMMANDS:
            if cmd in text:
                selector, value = self._extract_type(text)
                if selector:
                    return "type", {"selector": selector, "text": value or ""}
                else:
                    raise ValueError("Type command requires a CSS selector")

        raise ValueError(
            f"Unknown command: {command_text}. Try 'help' for available commands."
        )

    def _extract_url(self, text: str) -> Optional[str]:
        """Extract URL from command text."""
        # Check for URL pattern
        if "http://" in text or "https://" in text:
            for word in text.split():
                if word.startswith("http://") or word.startswith("https://"):
                    return word
        # Check for domain pattern
        for word in text.split():
            if "." in word and not word.startswith("http"):
                return f"https://{word}"
        return None

    def _extract_selector(self, text: str) -> Optional[str]:
        """Extract CSS selector from command text."""
        # Try to find selector in common patterns
        import re

        # ID selector: #something (including compound selectors like #id.class)
        match = re.search(r"#\w+(?:\.\w+)?", text)
        if match:
            return match.group()

        # Class selector: .something (including compound selectors)
        match = re.search(r"\.[a-zA-Z][a-zA-Z0-9-]*(?:\.[a-zA-Z][a-zA-Z0-9-]*)?", text)
        if match:
            return match.group()

        # Element selector
        match = re.search(r"\b(div|span|a|button|input|form|section|article)\b", text)
        if match:
            return match.group()

        return None

    def _extract_type(self, text: str) -> tuple[Optional[str], Optional[str]]:
        """Extract selector and value from type command."""
        """Extract selector and value from type command."""
        # Try pattern: "type X into Y" or "type X in Y"
        import re

        # Pattern: type <value> into <selector>
        match = re.search(
            r"type\s+(.+?)\s+into\s+(#\w+(?:\.\w+)?|\.\w+(?:-\w+)*(?:\.\w+(?:-\w+)*)?|\w+)",
            text,
        )
        if match:
            return match.group(2), match.group(1)

        # Pattern: <value> in <selector>
        match = re.search(
            r"(.+?)\s+in\s+(#\w+(?:\.\w+)?|\.\w+(?:-\w+)*(?:\.\w+(?:-\w+)*)?|\w+)", text
        )
        if match:
            return match.group(2), match.group(1)

        # Pattern: fill <selector> with <value>
        match = re.search(
            r"fill\s+(#\w+(?:\.\w+)?|\.\w+(?:-\w+)*(?:\.\w+(?:-\w+)*)?|\w+)\s+with\s+(.+)",
            text,
        )
        if match:
            return match.group(1), match.group(2)

        # Pattern: <value> into <selector> (like "search query into input[name=q]")
        match = re.search(
            r'(.+?)\s+into\s+(#\w+(?:\.\w+)?|\.\w+(?:-\w+)*(?:\.\w+(?:-\w+)*)?|\w+(?:\[[\w-]+(=["\']?[\w-]+["\']?)?\])?)',
            text,
        )
        if match:
            return match.group(2), match.group(1)

        return None, None

    def validate_selector(self, selector: str) -> bool:
        """Validate CSS selector syntax.

        Args:
            selector: CSS selector string to validate

        Returns:
            True if valid selector
        """
        import re

        # Empty selector is invalid
        if not selector or not selector.strip():
            return False

        # Cannot start with a number
        if selector[0].isdigit():
            return False

        # Basic patterns
        if selector.startswith("#"):
            # ID selector: #id or #id.class
            return bool(re.match(r"^#\w+(?:\.\w+)?$", selector))

        if selector.startswith("."):
            # Class selector: .class or .class-name or .class-name.class
            return bool(
                re.match(
                    r"^\.[a-zA-Z][a-zA-Z0-9-]*(?:\.[a-zA-Z][a-zA-Z0-9-]*)?$", selector
                )
            )

        # Element selector: div, input, etc.
        if re.match(r"^[a-zA-Z][a-zA-Z0-9-]*$", selector):
            return True

        # Complex selectors
        complex_pattern = r'^[.#]?[\w-]+(\[[\w-]+(=["\']?[\w-]+["\']?)?\])?(\s*[>\s+]\s*[.#]?[\w-]+)*$'
        if re.match(complex_pattern, selector):
            return True

        return False
