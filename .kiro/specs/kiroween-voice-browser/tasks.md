# Implementation Plan: Kiroween Voice Browser

## Overview

This task plan breaks down the implementation of Kiroween Voice Browser into discrete, order-dependent steps. The application consists of three workers (Voice, Browser, TUI) communicating via a typed JSON event bus. Tasks are ordered to build infrastructure first, then implement core functionality, and finally integrate components.

## Tasks

- [ ] 1. Set up project structure and configuration
  - Create directory structure: `src/`, `src/events/`, `src/workers/`, `src/tui/`, `tests/`, `tests/unit/`, `tests/integration/`, `tests/e2e/`, `tests/generated/`
  - Create `pyproject.toml` with dependencies: `textual`, `playwright`, `livekit-agents`, `pydantic`, `pytest`, `pytest-asyncio`, `hypothesis`
  - Create `pytest.ini` with markers for e2e, voice, browser, and concurrency tests
  - Create `.kiro/specs/kiroween-voice-browser/.config.kiro` config file
  - _Requirements: 7.1, 7.2_

- [ ] 2. Implement event bus data models
  - [ ] 2.1 Create `src/events/__init__.py` and `src/events/models.py`
    - Define `EventType` enum with all event types
    - Create `BaseEvent` with `event_type`, `timestamp`, and `source` fields
    - Define `VoiceCommand`, `TextCommand`, `BrowserCommand` event types
    - Define `TelemetryEvent` with `telemetry_type` enum
    - Define `SystemReadyEvent`, `SystemErrorEvent`, `SystemStatusEvent`
    - _Requirements: 4.1, 4.2, 4.3_

  - [ ] 2.2 Write property test for event serialization round-trip
    - **Property 2: Event Serialization Round-Trip**
    - **Validates: Requirements 4.1, 4.2, 4.3**
    - Test JSON serialization/deserialization preserves all fields
    - Include new BrowserCommand types (diagnose, export_test, help)
    - Include selector_timeout telemetry type

  - [ ] 2.3 Create event bus queue management in `src/events/bus.py`
    - Implement `EventBus` class with `emit()` and `consume()` methods
    - Add validation wrapper for Pydantic model validation
    - Implement JSON serialization/deserialization helpers
    - _Requirements: 4.5_

  - [ ] 2.4 Validate new BrowserCommand types
    - Test BrowserCommand with diagnose, export_test, help command types
    - Test BrowserCommand with selector_timeout telemetry type
    - _Requirements: 0.1, 0.2, 0.3, 0.4, 3.6_

  - [ ]* 2.5 Write unit tests for event models
    - Test Pydantic validation with valid and invalid data
    - Test event type enforcement
    - Test timestamp auto-generation
    - _Requirements: 4.2, 4.3, 4.4_

- [ ] 3. Implement VoiceWorker
  - [ ] 3.1 Create `src/workers/voice_worker.py`
    - Implement `VoiceWorker` class with asyncio.Queue output
    - Add `connect()` method for LiveKit WebRTC connection
    - Add `start_listening()` method for audio transcription
    - Add `stop()` method for graceful shutdown
    - Implement transcription callback that emits `VoiceCommand` events
    - _Requirements: 1.1, 1.2, 1.3_

  - [ ] 3.2 Implement connection retry logic
    - Add retry loop with 5-second intervals on connection failure
    - Emit `SystemStatusEvent` with retry progress (0.0 to 1.0 per attempt)
    - After 3 failed attempts, emit `SystemErrorEvent` and shutdown
    - _Requirements: 1.4_

  - [ ]* 3.3 Write unit tests for voice worker
    - Test transcription flow with mock audio
    - Test connection retry logic (5-second intervals)
    - Test error handling for missing microphone
    - Test event emission validation
    - _Requirements: 7.4_

  - [ ]* 3.4 Write property test for connection retry interval
    - **Property 5: Connection Retry Interval**
    - **Validates: Requirements 1.4**
    - Verify exact 5-second interval between retry attempts

- [ ] 4. Implement BrowserWorker
  - [ ] 4.1 Create `src/workers/browser_worker.py`
    - Implement `BrowserWorker` class with input/output queues
    - Add `launch_browser()` method using Playwright Chromium
    - Add `create_page()` method for new browser tab
    - Implement `execute_command(cmd)` to process `BrowserCommand` events
    - Add `navigate()`, `click()`, `type_text()`, `scroll()`, `evaluate()`, `get_page_info()`, `wait_for_selector(selector, timeout)` methods
    - _Requirements: 3.1_

  - [ ] 4.2 Implement telemetry event emission
    - Emit `TelemetryEvent` with `navigation_start` type before navigation
    - Emit `TelemetryEvent` with `navigation_complete` type after successful navigation
    - Emit `TelemetryEvent` with `error` type and details on failures
    - Emit periodic `TelemetryEvent` updates every 1 second during long operations
    - _Requirements: 3.2, 3.3, 3.4_

  - [ ] 4.3 Implement selector timeout error handling
    - Catch Playwright timeout exceptions for selectors
    - Emit `TelemetryEvent` with error type "selector_timeout"
    - Include selector and timeout duration in message
    - Log full error details for debugging
    - Continue processing subsequent commands
    - _Requirements: 3.6_

  - [ ] 4.4 Implement browser crash recovery
    - Detect Chromium process exit
    - Emit `TelemetryEvent` with `browser_restart` type
    - Restart browser within 10 seconds
    - Re-initialize Page context
    - Log restart event with details
    - _Requirements: 3.5_

  - [ ]* 4.5 Write unit tests for browser worker
    - Test command execution (navigate, click, type, scroll, evaluate)
    - Test telemetry event emission
    - Test error injection and handling
    - Test selector timeout error emission
    - Test browser restart timing (within 10 seconds)
    - _Requirements: 7.3_

  - [ ]* 4.6 Write property test for browser crash recovery timing
    - **Property 6: Browser Crash Recovery Timing**
    - **Validates: Requirements 3.5**
    - Verify browser restart occurs within 10 seconds of crash detection

- [ ] 5. Implement TextualTUI
  - [ ] 5.1 Create `src/tui/__init__.py` and `src/tui/app.py`
    - Implement `KiroweenTUI` class extending `textual.app.App`
    - Add command bar widget for text input
    - Add status bar widget showing URL and page title
    - Add history panel for command history
    - Implement `on_voice_command(cmd)` to add commands to history
    - Implement `on_telemetry(event)` to update status bar
    - Implement `submit_text_command()` to emit `TextCommand` events
    - Implement `display_command_help()` to show available commands
    - _Requirements: 5.1, 5.2, 5.4_

  - [ ] 5.2 Implement error display
    - Add error indicator component
    - Implement `display_error(message)` method
    - Catch Textual exceptions and display visible error indicator
    - Log full traceback for debugging
    - _Requirements: 5.5_

  - [ ] 5.3 Add periodic status updates
    - Update status bar with browser state
    - Display connection status indicators
    - Show live telemetry updates
    - _Requirements: 5.3_

  - [ ]* 5.4 Write unit tests for TUI components
    - Test command bar input handling
    - Test status bar updates
    - Test history panel rendering
    - Test error display components
    - _Requirements: 7.1_

  - [ ]* 5.5 Write property test for TUI status display accuracy
    - **Property 9: TUI Status Display Accuracy**
    - **Validates: Requirements 5.3**
    - Verify status updates occur within one event loop cycle

- [ ] 6. Implement main application entry point
  - [ ] 6.1 Create `src/main.py`
    - Load configuration from environment variables
    - Create three asyncio.Queues (voice→tui, tui→browser, browser→tui)
    - Initialize EventBus with validation
    - Start all three workers concurrently
    - Wait for `SystemReadyEvent` or `SystemErrorEvent`
    - Handle graceful shutdown on SIGTERM/SIGINT
    - _Requirements: 6.1, 6.2, 6.3, 6.4_

  - [ ] 6.2 Implement event routing
    - Route `VoiceCommand` and `TextCommand` to BrowserWorker
    - Route `TelemetryEvent` to TextualTUI
    - Route `SystemReadyEvent`, `SystemErrorEvent`, `SystemStatusEvent` to all components
    - Implement event bus validation and error handling
    - _Requirements: 4.5_

  - [ ] 6.3 Implement graceful shutdown sequence
    - Emit `SystemStatusEvent: "Shutting down..."`
    - Signal all workers to stop
    - Wait for worker shutdown confirmation
    - Flush remaining events in queues
    - Exit cleanly with code 0
    - _Requirements: 6.5_

  - [ ]* 6.4 Write integration tests for main application
    - Test full initialization sequence
    - Test concurrent worker startup
    - Test graceful shutdown sequence
    - Test error handling during initialization
    - _Requirements: 7.1_

  - [ ]* 6.5 Write property test for system initialization atomicity
    - **Property 7: System Initialization Atomicity**
    - **Validates: Requirements 6.3, 6.4**
    - Verify exactly one SystemReadyEvent or one SystemErrorEvent is emitted

- [ ] 7. Implement integration tasks
  - [ ] 7.1 Wire workers together with event bus
    - Connect VoiceWorker output to EventBus input
    - Connect TextualTUI output to EventBus input
    - Connect EventBus output to BrowserWorker input
    - Connect BrowserWorker telemetry to TextualTUI input
    - _Requirements: 4.5, 6.1_

  - [ ] 7.2 Implement CommandParser
    - Create `src/command_parser.py` with parse() method
    - Support command vocabulary: navigate, click, type, diagnose, export_test, help
    - Implement natural language variations (go to, visit, open → navigate)
    - Add validate_selector() for CSS selector validation
    - _Requirements: 0.1, 0.2, 0.3, 0.4_

  - [ ] 7.3 Test event flow end-to-end
    - Test voice command flow: LiveKit → VoiceWorker → EventBus → BrowserWorker → Telemetry
    - Test text command flow: TUI → EventBus → BrowserWorker → Telemetry
    - Verify event serialization/deserialization at each hop
    - _Requirements: 2.3, 3.1, 5.2_

  - [ ] 7.4 Test offline text mode
    - Test application startup without LiveKit configuration
    - Verify text-only mode with TUI command bar enabled
    - Verify voice features are disabled
    - Verify all text commands still function
    - Verify CommandParser works without LiveKit
    - _Requirements: 1.5, 2.4, 6a.2, 6a.4_

- [ ] 8. Implement end-to-end tests
  - [ ] 8.1 Create `tests/e2e/test_navigation.py`
    - Test navigation to demo pages via voice/text commands
    - Test DOM querying and manipulation
    - Test form interaction scenarios
    - _Requirements: 7.3_

  - [ ] 8.2 Create `tests/e2e/test_error_recovery.py`
    - Test connection failure and retry
    - Test browser crash and restart
    - Test validation failures and event discard
    - _Requirements: 7.1_

  - [ ]* 8.3 Write property tests for command equivalence
    - **Property 1: Voice and Text Command Equivalence**
    - **Validates: Requirements 2.3**
    - Test that voice and text commands produce identical browser actions

  - [ ]* 8.4 Write property test for command history inclusion
    - **Property 3: Command History Inclusion**
    - **Validates: Requirements 2.2, 5.2**
    - Verify all commands appear in history with timestamp and source

  - [ ]* 8.5 Write property test for telemetry completeness
    - **Property 4: Telemetry Completeness**
    - **Validates: Requirements 3.2, 3.3**
    - Verify all browser operations emit appropriate telemetry

- [ ] 9. Final checkpoint - Ensure all tests pass
  - Ensure all unit tests pass
  - Ensure all integration tests pass
  - Ensure all e2e tests pass
  - Ensure property-based tests pass (100+ iterations per property)
  - Run full test suite with pytest-asyncio and pytest-playwright
  - Ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Core implementation tasks (without `*`) must be completed for a working system
- Property-based tests validate universal correctness properties from the design
- Unit tests validate specific examples and edge cases
- Integration tests validate worker communication and event flow
- E2E tests validate browser automation scenarios
- Each task references specific requirements for traceability

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1"] },
    { "id": 1, "tasks": ["2.1"] },
    { "id": 2, "tasks": ["2.2", "2.3"] },
    { "id": 3, "tasks": ["2.4"] },
    { "id": 4, "tasks": ["3.1"] },
    { "id": 5, "tasks": ["3.2"] },
    { "id": 6, "tasks": ["3.3", "3.4"] },
    { "id": 7, "tasks": ["4.1"] },
    { "id": 8, "tasks": ["4.2"] },
    { "id": 9, "tasks": ["4.3"] },
    { "id": 10, "tasks": ["4.4", "4.5"] },
    { "id": 11, "tasks": ["5.1"] },
    { "id": 12, "tasks": ["5.2", "5.3"] },
    { "id": 13, "tasks": ["5.4", "5.5"] },
    { "id": 14, "tasks": ["6.1"] },
    { "id": 15, "tasks": ["6.2", "6.3"] },
    { "id": 16, "tasks": ["6.4", "6.5"] },
    { "id": 17, "tasks": ["7.1", "7.2", "7.3"] },
    { "id": 18, "tasks": ["8.1", "8.2"] },
    { "id": 19, "tasks": ["8.3", "8.4", "8.5"] },
    { "id": 20, "tasks": ["9"] }
  ]
}
```