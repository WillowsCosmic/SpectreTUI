# Project Structure Steering Document

## Directory Layout

```
kiroween-voice-browser/
├── .kiro/
│   ├── specs/              # Spec documents (requirements.md, design.md, tasks.md)
│   └── steering/           # This steering docs (product.md, tech.md, structure.md)
├── src/
│   ├── ipc/                # Inter-process communication layer
│   │   ├── __init__.py
│   │   ├── models.py       # Pydantic models for event types
│   │   └── bus.py          # Queue-based event bus implementation
│   ├── browser/            # Playwright browser automation
│   │   ├── __init__.py
│   │   ├── worker.py       # BrowserWorker class
│   │   └── demo.py         # Demo application scaffolding
│   ├── voice/              # LiveKit voice agent
│   │   ├── __init__.py
│   │   ├── worker.py       # VoiceWorker class
│   │   └── transcriber.py  # Transcription adapter
│   └── tui/                # Textual TUI
│       ├── __init__.py
│       ├── app.py          # Main TextualApp
│       ├── widgets/        # TUI widgets
│       │   ├── __init__.py
│       │   ├── command_bar.py
│       │   └── output_log.py
│       └── commands.py     # Command parsing and routing
├── fixtures/
│   └── demo_app/           # Static web app for testing
│       ├── index.html
│       └── styles.css
├── tests/
│   ├── __init__.py
│   ├── unit/               # Unit tests (worker logic)
│   │   ├── __init__.py
│   │   ├── test_ipc_models.py
│   │   └── test_bus.py
│   ├── integration/        # Integration tests (event bus)
│   │   ├── __init__.py
│   │   ├── test_full_pipeline.py
│   │   └── test_worker_interaction.py
│   └── generated/          # Auto-generated test data
│       └── __init__.py
├── pyproject.toml          # Project metadata and dependencies
├── README.md               # Project overview
└── .gitignore
```

## Module Responsibilities

### `src/ipc/` (Inter-Process Communication)

- **Purpose**: Define all event types and manage message queues
- **Key Classes**:
  - `BrowserCommand` (TUI → Browser)
  - `TelemetryEvent` (Browser → Voice)
  - `VoiceCommand` (Voice → Browser)
  - `TextCommand` (TUI → Browser)
  - `EventBus` (manages queues and routing)
- **Rules**:
  - All models must be Pydantic v2 with `model_serializer` for JSON
  - Queue sizes bounded (default 100)
  - Non-blocking put with timeout

### `src/browser/` (Browser Automation)

- **Purpose**: Control Chromium via Playwright for web interaction
- **Key Classes**:
  - `BrowserWorker` (manages context, pages, events)
  - `DemoAppServer` (serves fixtures/demo_app/ for testing)
- **Responsibilities**:
  - Launch/terminate browser context
  - Execute JavaScript in page context
  - Emit `TelemetryEvent` on navigation/DOM changes
  - Accept `BrowserCommand` via queue

### `src/voice/` (Voice Processing)

- **Purpose**: Handle LiveKit voice agent and transcription
- **Key Classes**:
  - `VoiceWorker` (manages LiveKit session)
  - `AudioInputAdapter` (interfaces with LiveKit)
  - `TranscriptionAdapter` (receives transcriptions)
- **Responsibilities**:
  - Connect to LiveKit room
  - Receive audio input and transcribe
  - Emit `VoiceCommand` to browser worker
  - Handle offline fallback (no transcriptions)

### `src/tui/` (Textual Interface)

- **Purpose**: User-facing terminal UI with command bar
- **Key Classes**:
  - `VoiceBrowserApp` (main TextualApp)
  - `CommandBar` (input widget)
  - `OutputLog` (display widget)
- **Responsibilities**:
  - Accept text commands
  - Display browser actions and telemetry
  - Route commands to `EventBus` as `TextCommand`

## Import Dependencies (No Cycles)

```
tui → ipc (for TextCommand)
voice → ipc (for VoiceCommand, TelemetryEvent)
browser → ipc (for BrowserCommand, TelemetryEvent)
voice ↔ browser (via TelemetryEvent bus)
```

## Build & Test Commands

```bash
# Install dependencies
uv sync

# Run linter
ruff check src/ tests/

# Run type checker
mypy src/ tests/

# Run unit tests
pytest tests/unit/ -v

# Run integration tests
pytest tests/integration/ -v

# Run e2e with Playwright
pytest tests/ -m e2e --browser chromium

# Generate test fixtures
python -m tests.generated.fixtures
```