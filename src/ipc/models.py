"""Pydantic models for IPC event types."""

from datetime import datetime
from enum import Enum
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class EventType(str, Enum):
    """All valid event types in the event bus."""

    VOICE_COMMAND = "voice_command"
    TEXT_COMMAND = "text_command"
    BROWSER_COMMAND = "browser_command"
    TELEMETRY = "telemetry"
    SYSTEM_READY = "system_ready"
    SYSTEM_ERROR = "system_error"
    SYSTEM_STATUS = "system_status"


class BaseEvent(BaseModel, extra="forbid"):
    """Base event type with common fields."""

    event_type: EventType
    timestamp: datetime = Field(default_factory=datetime.now)
    source: Optional[str] = Field(
        None, description="Worker name that emitted the event"
    )


# Voice Commands


class VoiceCommand(BaseEvent):
    """Voice or text command from user."""

    event_type: Literal[EventType.VOICE_COMMAND] = EventType.VOICE_COMMAND
    command_text: str = Field(..., min_length=1, max_length=1000)
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)

    @field_validator("command_text")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        return v.strip()


class TextCommand(BaseEvent):
    """Text command from TUI command bar."""

    event_type: Literal[EventType.TEXT_COMMAND] = EventType.TEXT_COMMAND
    command_text: str = Field(..., min_length=1, max_length=1000)

    @field_validator("command_text")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        return v.strip()


# Browser Commands


class BrowserCommandType(str, Enum):
    """Command types supported by BrowserWorker."""

    NAVIGATE = "navigate"
    CLICK = "click"
    TYPE = "type"
    SCROLL = "scroll"
    EVALUATE = "evaluate"
    GET_PAGE_INFO = "get_page_info"
    DIAGNOSE = "diagnose"
    EXPORT_TEST = "export_test"
    EXORCISE = "exorcise"
    HELP = "help"


class BrowserCommand(BaseEvent):
    """Command to control browser."""

    event_type: Literal[EventType.BROWSER_COMMAND] = EventType.BROWSER_COMMAND
    command_type: BrowserCommandType
    target_url: Optional[str] = Field(None, description="For navigate command")
    selector: Optional[str] = Field(None, description="For click/type commands")
    text: Optional[str] = Field(
        None, description="For type command or diagnostic output"
    )
    x_offset: Optional[int] = Field(None, description="For scroll command")
    y_offset: Optional[int] = Field(None, description="For scroll command")
    script: Optional[str] = Field(None, description="For evaluate command")


# Telemetry Events


class TelemetryEventType(str, Enum):
    """Types of telemetry events."""

    NAVIGATION_START = "navigation_start"
    NAVIGATION_COMPLETE = "navigation_complete"
    ERROR = "error"
    UPDATE = "update"
    BROWSER_RESTART = "browser_restart"
    SELECTOR_TIMEOUT = "selector_timeout"


class TelemetryEvent(BaseEvent):
    """System status and telemetry."""

    event_type: Literal[EventType.TELEMETRY] = EventType.TELEMETRY
    telemetry_type: TelemetryEventType
    message: str
    details: Optional[dict[str, Any]] = Field(None)
    severity: Literal["info", "warn", "error"] = "info"


# System Events


class SystemReadyEvent(BaseEvent):
    """All workers initialized successfully."""

    event_type: Literal[EventType.SYSTEM_READY] = EventType.SYSTEM_READY


class SystemErrorEvent(BaseEvent):
    """Error during initialization or runtime."""

    event_type: Literal[EventType.SYSTEM_ERROR] = EventType.SYSTEM_ERROR
    error_type: str
    error_message: str
    worker: Optional[str] = Field(None)


class SystemStatusEvent(BaseEvent):
    """Periodic status during initialization."""

    event_type: Literal[EventType.SYSTEM_STATUS] = EventType.SYSTEM_STATUS
    status: str
    progress: float = Field(..., ge=0.0, le=1.0)
    worker: Optional[str] = Field(None)
