# Design Document

## Overview

Kiroween Voice Browser is a Python 3.12 application that provides a voice-controlled web browser interface. Users can navigate and interact with web applications using natural language voice commands through LiveKit's WebRTC voice agent. The application includes a Textual terminal user interface (TUI) with a command bar for text-based command input, enabling offline operation without microphone access or LiveKit API credentials. The system is architected with decoupled workers for voice processing, browser control, and UI rendering that communicate via a typed asyncio.Queue JSON event bus.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         Kiroween Voice Browser                               │
│                              (Main Process)                                  │
└─────────────────────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Event Bus (asyncio.Queue)                          │
│                    Typed JSON Events (Pydantic Models)                       │
└─────────────────────────────────────────────────────────────────────────────┘
                    ▲              ▲              ▲
                    │              │              │
         ┌──────────┴─────┐ ┌─────┴──────┐ ┌────┴────────────┐
         │                │ │            │ │                 │
         ▼                ▼ ▼            ▼ ▼                 ▼
┌────────────────┐ ┌───────────────┐ ┌───────────────┐ ┌──────────────────┐
│  Textual TUI   │ │ LiveKit Voice │ │ Playwright    │ │   Config/Lifecycle│
│   (Main Loop)  │ │   Worker      │ │  Browser      │ │     (Main)        │
└────────────────┘ │  (WebRTC)     │ │  Worker       │ └──────────────────┘
└────────────────┘ └───────────────┘ └───────────────┘
     ▲                   │                  │
     │                   ▼                  ▼
     │          ┌────────────────┐ ┌────────────────┐
     │          │ VoiceCommand   │ │ BrowserCommand │
     │          │ TelemetryEvent │ │ TelemetryEvent │
     └──────────┤ TextCommand    │ │ Navigation     │
                │ StatusUpdates  │ │ DOM Actions    │
                └────────────────┘ └────────────────┘
```

## Components and Interfaces

### Component: CommandParser

**Purpose**: Parses natural language commands to determine intent and extract parameters.

**Command Vocabulary**:
- `navigate` - Navigate to URL: "navigate to docs.python.org", "go to example.com", "visit https://site.com"
- `click` - Click element by selector: "click #submit", "click .nav-link.active"
- `type` - Type text into element: "type username into #email", "type search query into input[name=q]"
- `diagnose` - Print browser state: "diagnose", "status", "what is this"
- `export_test` - Export page state: "export test data", "dump page source"
- `help` - Show available commands: "help", "show commands"

**Key Methods**:
- `parse(command_text)`: Parse text and return (intent, parameters)
- `validate_selector(selector)`: Validate CSS selector syntax
- `extract_url(text)`: Extract URL from natural language
- `extract_selector(text)`: Extract CSS selector from natural language
- `extract_text(text)`: Extract text content for typing

---

### Component: VoiceWorker

**Purpose**: Handles WebRTC voice recognition and text-to-speech via LiveKit agents.

**Interfaces**:
- Input: None (listens to LiveKit audio stream)
- Output: `asyncio.Queue` for VoiceCommand events
- Connection: LiveKit WebRTC server via `livekit-agents` library

**Key Methods**:
- `connect()`: Establish WebRTC connection to LiveKit
- `start_listening()`: Begin audio transcription
- `stop()`: Gracefully close connection
- `on_transcription(text, confidence)`: Callback for transcription results

**Dependencies**:
- `livekit-agents` (WebRTC)
- `pyaudio` or `sounddevice` (audio input)

---

### Component: BrowserWorker

**Purpose**: Controls Chromium browser sessions using Playwright.

**Interfaces**:
- Input: `asyncio.Queue` for BrowserCommand events
- Output: `asyncio.Queue` for TelemetryEvent events
- Browser: Playwright Page object for DOM interaction

**Key Methods**:
- `launch_browser()`: Start Chromium process
- `create_page()`: Create new browser tab
- `execute_command(cmd)`: Process BrowserCommand
- `navigate(url)`: Navigate to URL
- `click(selector)`: Click element by selector
- `type_text(selector, text)`: Type text into element
- `scroll(x, y)`: Scroll page
- `evaluate(script)`: Execute JavaScript
- `get_page_info()`: Get URL and title
- `wait_for_selector(selector, timeout)`: Wait for element with timeout

**Dependencies**:
- `playwright` (Chromium control)
- `pydantic` (command validation)

**Error Handling**:
- **Selector timeout**: If Playwright selector times out (default 30 seconds), emit TelemetryEvent with error type "selector_timeout", message containing selector and timeout duration
- **Navigation error**: Catch Playwright navigation errors, emit TelemetryEvent with error details
- **Browser crash**: Detect Chromium process exit, emit TelemetryEvent with browser_restart type, restart within 10 seconds

---

### Component: TextualTUI

**Purpose**: Terminal-based user interface using the Textual framework.

**Interfaces**:
- Input: `asyncio.Queue` for VoiceCommand events
- Output: `asyncio.Queue` for TextCommand events
- Display: Command bar, status bar, history panel

**Key Methods**:
- `run()`: Start Textual application
- `on_voice_command(cmd)`: Handle VoiceCommand
- `on_telemetry(event)`: Update status bar
- `submit_text_command()`: Emit TextCommand
- `display_error(message)`: Show error indicator
- `display_command_help()`: Show available commands

**Dependencies**:
- `textual` (TUI framework)
- `rich` (terminal formatting)

---

### Component: EventBus

**Purpose**: Typed JSON event bus connecting all components.

**Interfaces**:
- Input: `asyncio.Queue` for events
- Output: Multiple consumer queues per worker
- Validation: Pydantic model validation

**Key Methods**:
- `emit(event)`: Add event to bus
- `consume(queue)`: Register consumer queue
- `validate(event)`: Validate against schema
- `serialize(event)`: Convert to JSON
- `deserialize(data)`: Parse from JSON

**Dependencies**:
- `pydantic` (validation)
- `json` (serialization)

---

## Configuration

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `LIVEKIT_URL` | No | None | LiveKit server URL (e.g., `wss://your-room.livekit.cloud`) |
| `LIVEKIT_API_KEY` | No | None | LiveKit API key |
| `LIVEKIT_API_SECRET` | No | None | LiveKit API secret |
| `BROWSER_TIMEOUT` | No | `30000` | Playwright timeout in milliseconds for selectors |
| `LOG_LEVEL` | No | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR) |

### Configuration Behavior

**When LiveKit credentials are provided:**
1. VoiceWorker attempts to connect to LiveKit WebRTC server
2. On success, voice transcription is enabled
3. On failure after 3 retry attempts, SystemErrorEvent emitted

**When LiveKit credentials are NOT provided:**
1. VoiceWorker logs warning message
2. System operates in text-only mode
3. All voice features are disabled
4. TUI command bar remains fully functional
5. Text commands work identically to voice commands

---

## Data Models

### Event Bus Message Types

All events are JSON-serializable Pydantic models with strict validation.

```python
# src/events/models.py

from pydantic import BaseModel, Field, field_validator
from typing import Optional, Literal, Any
from datetime import datetime
from enum import Enum


class EventType(str, Enum):
    """All valid event types in the event bus"""
    VOICE_COMMAND = "voice_command"
    TEXT_COMMAND = "text_command"
    BROWSER_COMMAND = "browser_command"
    TELEMETRY = "telemetry"
    SYSTEM_READY = "system_ready"
    SYSTEM_ERROR = "system_error"
    SYSTEM_STATUS = "system_status"


class BaseEvent(BaseModel, extra="forbid"):
    """Base event type with common fields"""
    event_type: EventType
    timestamp: datetime = Field(default_factory=datetime.now)
    source: Optional[str] = None  # Worker name that emitted the event


# Voice Commands

class VoiceCommand(BaseEvent):
    """Voice or text command from user"""
    event_type: Literal[EventType.VOICE_COMMAND] = EventType.VOICE_COMMAND
    command_text: str = Field(min_length=1, max_length=1000)
    confidence: Optional[float] = Field(ge=0.0, le=1.0, default=None)
    
    @field_validator("command_text")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        return v.strip()


class TextCommand(BaseEvent):
    """Text command from TUI command bar"""
    event_type: Literal[EventType.TEXT_COMMAND] = EventType.TEXT_COMMAND
    command_text: str = Field(min_length=1, max_length=1000)


# Browser Commands

class BrowserCommandType(str, Enum):
    """Command types supported by BrowserWorker"""
    NAVIGATE = "navigate"
    CLICK = "click"
    TYPE = "type"
    SCROLL = "scroll"
    EVALUATE = "evaluate"
    GET_PAGE_INFO = "get_page_info"
    DIAGNOSE = "diagnose"
    EXPORT_TEST = "export_test"
    HELP = "help"


class BrowserCommand(BaseEvent):
    """Command to control browser"""
    event_type: Literal[EventType.BROWSER_COMMAND] = EventType.BROWSER_COMMAND
    command_type: BrowserCommandType
    target_url: Optional[str] = None  # For navigate command
    selector: Optional[str] = None    # For click/type commands
    text: Optional[str] = None        # For type command or diagnostic output
    x_offset: Optional[int] = None    # For scroll command
    y_offset: Optional[int] = None    # For scroll command
    script: Optional[str] = None      # For evaluate command


# Telemetry Events

class TelemetryEventType(str, Enum):
    """Types of telemetry events"""
    NAVIGATION_START = "navigation_start"
    NAVIGATION_COMPLETE = "navigation_complete"
    ERROR = "error"
    UPDATE = "update"
    BROWSER_RESTART = "browser_restart"
    SELECTOR_TIMEOUT = "selector_timeout"


class TelemetryEvent(BaseEvent):
    """System status and telemetry"""
    event_type: Literal[EventType.TELEMETRY] = EventType.TELEMETRY
    telemetry_type: TelemetryEventType
    message: str
    details: Optional[dict[str, Any]] = None
    severity: Literal["info", "warn", "error"] = "info"


# System Events

class SystemReadyEvent(BaseEvent):
    """All workers initialized successfully"""
    event_type: Literal[EventType.SYSTEM_READY] = EventType.SYSTEM_READY


class SystemErrorEvent(BaseEvent):
    """Error during initialization or runtime"""
    event_type: Literal[EventType.SYSTEM_ERROR] = EventType.SYSTEM_ERROR
    error_type: str
    error_message: str
    worker: Optional[str] = None


class SystemStatusEvent(BaseEvent):
    """Periodic status during initialization"""
    event_type: Literal[EventType.SYSTEM_STATUS] = EventType.SYSTEM_STATUS
    status: str
    progress: float = Field(ge=0.0, le=1.0)
    worker: Optional[str] = None
```

## Data Flow

### Command Parsing Flow

```
1. User enters command via voice or text
2. CommandParser analyzes command text to determine intent:
   - "navigate to docs.python.org" → (navigate, {"target_url": "docs.python.org"})
   - "click #submit" → (click, {"selector": "#submit"})
   - "type username into #email" → (type, {"selector": "#email", "text": "username"})
   - "diagnose" → (diagnose, {})
   - "export test data" → (export_test, {})
   - "help" → (help, {})
3. BrowserCommand event emitted with parsed intent and parameters
4. BrowserWorker executes command on Page
5. TelemetryEvent emitted with operation result
```

### Initialization Flow

```
1. main.py loads configuration from environment variables
2. Main process creates three asyncio.Queues (one per direction)
3. All three workers are started concurrently:
   - VoiceWorker: Connects to LiveKit, starts audio listener
   - BrowserWorker: Launches Chromium, creates Page context
   - TextualTUI: Starts Textual application event loop
4. SystemReadyEvent emitted when all workers report ready
```

### Voice Command Flow

```
1. LiveKit receives audio via WebRTC
2. VoiceWorker transcribes audio to text
3. VoiceWorker emits VoiceCommand to Event Bus
4. TextualTUI receives VoiceCommand and logs to history
5. BrowserWorker receives VoiceCommand and:
   - Parses command text to determine intent using CommandParser
   - Emits BrowserCommand to Event Bus
   - Executes DOM action on Page
   - Emits TelemetryEvent with result
6. TextualTUI updates display with telemetry
```

### Text Command Flow

```
1. User types command in TUI command bar
2. TextualTUI emits TextCommand to Event Bus
3. TextCommand processed identically to VoiceCommand
4. BrowserWorker executes command as above
```

### Browser Command Flow

```
1. BrowserWorker receives BrowserCommand
2. BrowserCommand validated against schema
3. Page action executed (navigation, click, type, etc.)
4. TelemetryEvent emitted with:
   - Current URL and title
   - Operation duration
   - Any errors encountered
5. Periodic status updates every 1 second during long operations
6. TextualTUI updates display with telemetry
```

## Error Handling

### Connection Errors

**VoiceWorker: LiveKit connection failure**
- Log error with traceback
- Retry connection every 5 seconds
- Emit SystemStatusEvent with retry progress
- After 3 failed attempts, emit SystemErrorEvent and shutdown

**BrowserWorker: Chromium crash**
- Detect process exit
- Emit TelemetryEvent with browser_restart type
- Restart browser within 10 seconds
- Re-initialize Page context
- Log restart event with details

**BrowserWorker: Navigation error**
- Catch Playwright navigation errors
- Emit TelemetryEvent with error type and details
- Continue processing subsequent commands

**BrowserWorker: Selector timeout**
- If Playwright selector times out (default 30 seconds), emit TelemetryEvent with error type "selector_timeout"
- Message includes selector and timeout duration
- Log full error details for debugging
- Continue processing subsequent commands (graceful degradation)

### Validation Errors

**Event Bus: Invalid JSON payload**
- Log validation error with schema details
- Discard event
- Emit SystemStatusEvent with error count

**Event Bus: Invalid Pydantic model**
- Catch ValidationError exception
- Log error with field details
- Discard event
- Continue processing queue

### TUI Errors

**Render error**
- Catch in Textual exception handler
- Display error indicator on screen
- Log full traceback
- Continue running (don't crash TUI)

### Graceful Shutdown

**Shutdown sequence:**
1. Receive shutdown signal (SIGTERM/SIGINT)
2. Emit SystemStatusEvent: "Shutting down..."
3. Signal all workers to stop:
   - VoiceWorker: Close WebRTC connection
   - BrowserWorker: Close Page and browser context
   - TextualTUI: Stop application
4. Wait for worker shutdown confirmation
5. Flush any remaining events in queues
6. Exit cleanly with exit code 0

## Testing Strategy

### Unit Tests (`tests/unit/`)

**VoiceWorker Tests:**
- Transcription flow with mock audio
- Connection retry logic (5-second intervals)
- Error handling for missing microphone
- Event emission validation

**BrowserWorker Tests:**
- Command execution (navigate, click, type, scroll, evaluate)
- Telemetry event emission
- Error injection and handling
- Browser restart timing (within 10 seconds)

**TUI Tests:**
- Command bar input handling
- Status bar updates
- History panel rendering
- Error display components

**Event Bus Tests:**
- JSON serialization/deserialization
- Pydantic validation
- Multiple producer/consumer scenarios
- Queue overflow handling

### Integration Tests (`tests/integration/`)

**End-to-End Tests:**
- Full voice command flow: speak → transcribe → browser action
- Text command flow: type → process → browser action
- Error recovery scenarios:
  - Connection failure and retry
  - Browser crash and restart
  - Validation failures

**Concurrency Tests:**
- Multiple commands in rapid succession
- Concurrent event bus access
- Queuebackpressure handling

### Playwright Tests (`tests/e2e/`)

**Browser Automation Tests:**
- Navigation to demo pages
- Form interaction via voice/text commands
- DOM querying and manipulation
- Error state detection

### Property-Based Tests (`tests/generated/`)

**Tested Properties:**
1. VoiceCommand round-trip: TextCommand → VoiceCommand → same content
2. Event serialization: Any valid event serializes and deserializes correctly
3. BrowserCommand idempotence: Multiple identical commands produce same state
4. Telemetry completeness: All browser operations emit appropriate telemetry
5. Error handling: Invalid events are discarded without crashing system

**Property Configuration:**
- Minimum 100 iterations per property
- Generators use `tests/generated/events/event_factories.py`
- Tag format: `Feature: kiroween-voice-browser, Property N: <description>`

### Test Configuration

```python
# pytest.ini
[pytest]
markers =
    e2e: End-to-end tests requiring browser automation
    voice: Tests for voice processing components
    browser: Tests for browser worker components
    concurrency: Tests for concurrent access and queue handling
asyncio_mode = auto
asyncio_default_fixture_loop_scope = module
```

### Fixtures

```python
# tests/conftest.py
@pytest.fixture
async def voice_command_generator():
    """Hypothesis generator for VoiceCommand events"""
    return generate_voice_commands()

@pytest.fixture
async def browser_worker(test_page):
    """Browser worker instance with test page"""
    return BrowserWorker(page=test_page)

@pytest.fixture
async def event_bus():
    """Test event bus instance"""
    return EventBus()

@pytest.fixture
async def mock_livekit_connection():
    """Mock LiveKit connection for voice worker tests"""
    return create_mock_livekit_connection()
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Voice and Text Command Equivalence

*For any* valid command text, whether received via voice transcription or text input, the system shall process the command identically and produce the same browser actions and telemetry events.

**Validates: Requirements 2.3**

### Property 2: Event Serialization Round-Trip

*For any* valid event instance (VoiceCommand, BrowserCommand, TelemetryEvent), serializing to JSON and deserializing back shall produce an equivalent event with identical field values.

**Validates: Requirements 4.1, 4.2, 4.3**

### Property 3: Command History Inclusion

*For any* VoiceCommand or TextCommand processed by the system, the Textual TUI shall include the command text in the command history panel with its timestamp and source.

**Validates: Requirements 2.2, 5.2**

### Property 4: Telemetry Event Completeness

*For any* browser operation (navigation, click, type, scroll, evaluate), the Playwright Browser Worker shall emit a TelemetryEvent containing the operation type, URL, timestamp, and either success status or error details.

**Validates: Requirements 3.2, 3.3**

### Property 5: Connection Retry Interval

*For any* LiveKit connection failure, the VoiceWorker shall wait exactly 5 seconds before attempting reconnection, and this interval shall be maintained across all consecutive failure-retry cycles.

**Validates: Requirements 1.4**

### Property 6: Browser Crash Recovery Timing

*For any* Chromium process crash detected by the BrowserWorker, the browser shall be restarted and a new Page context created within 10 seconds of the crash detection.

**Validates: Requirements 3.5**

### Property 7: System Initialization Atomicity

*For any* system startup, if all workers initialize successfully, the system shall emit exactly one SystemReadyEvent; if any worker fails initialization, the system shall emit exactly one SystemErrorEvent and shut down gracefully without partial operation.

**Validates: Requirements 6.3, 6.4**

### Property 8: Event Bus Type Safety

*For any* event emitted to the event bus, the receiving component shall validate the event against its expected Pydantic schema, and any event that fails validation shall be discarded with a logged error without affecting other events in the queue.

**Validates: Requirements 4.2, 4.3, 4.4**

### Property 9: TUI Status Display Accuracy

*For any* TelemetryEvent received, the Textual TUI shall update the status bar to reflect the system state contained in the telemetry data, and this update shall occur within one event loop cycle.

**Validates: Requirements 5.3**

### Property 10: Offline Text Mode Availability

*For any* application startup, if LiveKit configuration is not provided or voice input is unavailable, the system shall operate in text-only mode with the TUI command bar enabled and all voice-related features disabled.

**Validates: Requirements 1.5, 2.4**