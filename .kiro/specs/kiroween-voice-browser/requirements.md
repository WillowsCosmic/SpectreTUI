# Requirements Document

## Introduction

Kiroween Voice Browser is a Python 3.12 application that provides a voice-controlled web browser interface. Users can navigate and interact with web applications using natural language voice commands through LiveKit's WebRTC voice agent. The application includes a Textual terminal user interface (TUI) with a command bar for text-based command input, enabling offline operation without microphone access or LiveKit API credentials. The system is architected with decoupled workers for voice processing, browser control, and UI rendering that communicate via a typed asyncio.Queue JSON event bus.

## Glossary

- **Kiroween Voice Browser**: The main application that coordinates voice, browser, and UI components
- **LiveKit Voice Worker**: Component that handles WebRTC voice recognition and text-to-speech via LiveKit agents
- **Playwright Browser Worker**: Component that controls Chromium browser sessions using Playwright
- **Textual TUI**: Terminal-based user interface using the Textual framework
- **Event Bus**: Asyncio.Queue-based message bus that carries typed JSON events between components
- **BrowserCommand**: JSON event type sent to the browser worker to execute navigation or DOM actions
- **VoiceCommand**: JSON event type sent from the voice worker containing recognized speech
- **TelemetryEvent**: JSON event type containing status updates, metrics, and system events
- **Page**: Playwright Page object representing a browser tab (never passed across process boundaries)
- **Command Vocabulary**: Set of supported voice/text commands: navigate, click, type, diagnose, export_test, help

## Requirements

### Requirement 0: Command Vocabulary

**User Story:** As a user, I want to use a consistent set of voice/text commands, so that I can interact with the browser predictably.

#### Acceptance Criteria

1. THE Kiroween Voice Browser SHALL support the following command vocabulary:
   - **navigate**: Navigate to a URL (e.g., "navigate to docs.python.org" or "go to https://example.com")
   - **click**: Click an element by CSS selector (e.g., "click #submit-button" or "click .nav-link.active")
   - **type**: Type text into an element by CSS selector (e.g., "type username into #email" or "type search query into input[name=q]")
   - **diagnose**: Print current browser state including URL, title, and DOM snapshot
   - **export_test**: Export current page state for testing (HTML, screenshot, console logs)
   - **help**: Display available commands and usage examples
2. WHEN a command is recognized, THE BrowserWorker SHALL emit a TelemetryEvent indicating successful command parsing
3. WHEN a command is not recognized, THEN THE TextualTUI SHALL display an error message listing available commands
4. ALL commands SHALL be case-insensitive and support natural language variations (e.g., "go to", "visit", "open" all map to navigate)

### Requirement 1: Voice Command Processing

**User Story:** As a user, I want to speak commands to the application, so that I can control the browser without using a keyboard or mouse.

#### Acceptance Criteria

1. WHEN the application starts, THE LiveKit Voice Worker SHALL connect to a LiveKit server using WebRTC
2. WHEN voice input is received via WebRTC, THE LiveKit Voice Worker SHALL transcribe the audio to text
3. WHEN transcription completes, THE LiveKit Voice Worker SHALL emit a VoiceCommand JSON event to the Event Bus
4. IF LiveKit connection fails, THEN THE LiveKit Voice Worker SHALL log the error and retry connection every 5 seconds
5. IF audio input is unavailable (no microphone detected), THEN THE Kiroween Voice Browser SHALL switch to text-only mode and disable voice features

### Requirement 2: Text Command Fallback

**User Story:** As a user, I want to enter commands via a text input field in the TUI, so that I can use the application without a microphone or internet connection.

#### Acceptance Criteria

1. WHERE text command input is enabled, THE Textual TUI SHALL provide a command bar for text input
2. WHEN a user submits a text command, THE Textual TUI SHALL emit a VoiceCommand JSON event to the Event Bus with the text content
3. WHEN a VoiceCommand event is received, THE Kiroween Voice Browser SHALL process it identically to a transcribed voice command
4. IF LiveKit is not configured, THE Kiroween Voice Browser SHALL continue operating with text-only input

### Requirement 3: Browser Control

**User Story:** As a user, I want the browser to navigate and interact with web pages based on my commands, so that I can browse the web using voice or text.

#### Acceptance Criteria

1. WHEN a BrowserCommand event is received, THE Playwright Browser Worker SHALL execute the command using a Playwright Page
2. WHEN navigation completes, THE Playwright Browser Worker SHALL emit a TelemetryEvent containing page title and URL
3. WHEN an error occurs during command execution, THEN THE Playwright Browser Worker SHALL emit a TelemetryEvent with error details
4. WHILE a browser operation is in progress, THE Playwright Browser Worker SHALL emit periodic TelemetryEvent updates every 1 second
5. IF the Chromium process crashes, THEN THE Playwright Browser Worker SHALL attempt to restart the browser within 10 seconds
6. IF a Playwright selector times out while waiting for an element, THEN THE BrowserWorker SHALL emit a TelemetryEvent with error type "selector_timeout" and message containing the selector and timeout duration

### Requirement 4: Event Bus Communication

**User Story:** As a developer, I want components to communicate via typed JSON events, so that the system remains decoupled and type-safe.

#### Acceptance Criteria

1. WHEN any component sends an event, THE Event Bus SHALL accept only JSON-serializable data structures
2. WHEN a VoiceCommand event is emitted, THE Event Bus SHALL validate it against the VoiceCommand Pydantic schema before routing
3. WHEN an event is received, THE receiving component SHALL validate the JSON payload against its expected Pydantic schema
4. IF event validation fails, THEN THE Event Bus SHALL discard the event and log a validation error
5. WHERE concurrent components exist, THE Event Bus SHALL support multiple producers and consumers using asyncio.Queue

### Requirement 5: Textual TUI Display

**User Story:** As a user, I want to see the current browser state and command history in the terminal, so that I can monitor activity and verify commands.

#### Acceptance Criteria

1. WHILE the application is running, THE Textual TUI SHALL display the current browser URL and page title
2. WHEN a VoiceCommand is processed, THE Textual TUI SHALL log the command in a command history panel
3. WHEN a TelemetryEvent is received, THE Textual TUI SHALL update the status bar with system state information
4. WHERE user input is required, THE Textual TUI SHALL provide clear prompts and feedback
5. IF an error occurs, THEN THE Textual TUI SHALL display a visible error indicator

### Requirement 6: System Initialization

**User Story:** As a user, I want the application to start reliably, so that I can begin using it without manual configuration.

#### Acceptance Criteria

1. WHEN the application starts, THE Kiroween Voice Browser SHALL load configuration from environment variables
2. WHEN configuration loads successfully, THE Kiroween Voice Browser SHALL initialize all workers concurrently
3. WHEN all workers are initialized, THE Kiroween Voice Browser SHALL emit a SystemReady TelemetryEvent
4. IF any worker fails to initialize, THEN THE Kiroween Voice Browser SHALL emit a SystemError TelemetryEvent and shut down gracefully
5. WHILE initializing, THE Kiroween Voice Browser SHALL emit periodic SystemStatus TelemetryEvents

### Requirement 6a: LiveKit Configuration

**User Story:** As a developer, I want clear configuration behavior for LiveKit credentials, so that the application can run in offline mode when credentials are unavailable.

#### Acceptance Criteria

1. WHEN the LIVEKIT_URL environment variable is not set, THEN THE Kiroween Voice Browser SHALL log a warning and operate in text-only mode with voice features disabled
2. WHEN the LIVEKIT_URL environment variable is set but LIVEKIT_API_KEY or LIVEKIT_API_SECRET are missing, THEN THE Kiroween Voice Browser SHALL log a warning and operate in text-only mode
3. WHEN all LiveKit credentials are provided (LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET), THEN THE LiveKit Voice Worker SHALL attempt to connect to the WebRTC server
4. IF LiveKit connection succeeds, THEN THE Voice Worker SHALL begin listening for audio transcription
5. IF LiveKit connection fails after 3 retry attempts, THEN THE Kiroween Voice Browser SHALL emit a SystemErrorEvent and shut down gracefully

### Requirement 7: Testing and Validation

**User Story:** As a developer, I want the application to be thoroughly tested, so that I can ensure reliability and catch bugs early.

#### Acceptance Criteria

1. WHERE unit tests exist, THE Testing Framework SHALL run tests using pytest
2. WHERE Playwright integration tests exist, THE Testing Framework SHALL provide a pytest marker to run e2e tests
3. WHEN a test requires browser automation, THE Testing Framework SHALL provide a fixture that initializes a Playwright browser context
4. WHEN voice event tests run, THE Testing Framework SHALL allow mocking of the LiveKit Voice Worker
5. IF a test fails, THEN THE Testing Framework SHALL report the failure with detailed error messages

## Scope Boundaries

### Out of Scope

### Out of Scope

- **Authentication/Authorization**: The application does not handle user authentication or access control
- **Web Content Filtering**: The application does not filter or modify web content
- **Bookmark Management**: The application does not provide bookmark storage or synchronization
- **Download Management**: The application does not handle file downloads
- **Extension Support**: The application does not support browser extensions
- **Mobile Support**: The application is designed for Linux desktop only
- **Offline Voice Recognition**: Voice recognition requires LiveKit API connectivity
- **Multi-tab Management**: The application only controls a single browser tab
- **Form Filling Automation**: The application does not automatically fill forms or save credentials
- **Network Proxy Configuration**: Proxy settings are not configurable through the application
- **Video/Audio Playback Controls**: Media playback controls are not exposed through voice commands
- **Natural Language Processing**: Advanced NLP for complex multi-step commands is not implemented (use explicit command vocabulary)

### Future Considerations (Not in Current Scope)

- Multi-tab browser support
- Advanced form automation
- Speech synthesis (TTS) output to users
- Custom voice model training
- WebRTC TURN server configuration