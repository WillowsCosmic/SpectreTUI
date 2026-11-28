# Technical Steering Document

## Language & Runtime

- **Python 3.12** (minimum required for uv compatibility and typing features)

## Package Manager

- **uv** (faster than pip, native pip-compatible, excellent for monorepos)

## Core Dependencies

| Package | Purpose | Version Constraint |
|---------|---------|-------------------|
| `textual` | TUI framework | ^1.0.0 |
| `playwright` | Browser automation | ^1.40.0 |
| `livekit-agents` | Voice agent framework | ^0.7.0 |
| `pydantic` | Data validation | ^2.0.0 |
| `pytest-playwright` | Testing | ^0.4.0 |

## Development Dependencies

| Package | Purpose |
|---------|---------|
| `pytest` | Unit/integration tests |
| `ruff` | Linting |
| `mypy` | Type checking |
| `black` | Code formatting |

## Architecture Constraints

### Component Boundaries

```
┌─────────────────┐     JSON Events     ┌──────────────────┐
│   LiveKit Voice │ ◄─────────────────► │  Playwright      │
│   Worker        │     Telemetry       │  Browser Worker  │
└─────────────────┘                                     └──────────────────┘
         │                                                     │
         │          JSON Events                                │
         └──────────►─────────────────────────────────────────┘
                    Textual TUI
                    (Command Input)
```

### Event Bus Rules

1. All communication via `asyncio.Queue` instances
2. All messages are JSON-serializable Pydantic models
3. **NEVER** pass Playwright Page objects to LiveKit callbacks
4. Event types:
   - `BrowserCommand` (TUI → Browser): navigate, execute_js, screenshot
   - `TelemetryEvent` (Browser → Voice): dom_update, navigation_complete
   - `VoiceCommand` (LiveKit → Browser): parsed transcriptions
   - `TextCommand` (TUI → Browser): user-typed commands

### File Organization

```
src/
├── ipc/              # Event definitions and bus infrastructure
│   ├── __init__.py
│   ├── models.py     # Pydantic event models
│   └── bus.py        # Queue-based event routing
├── browser/          # Playwright automation
│   ├── __init__.py
│   ├── worker.py     # Browser worker class
│   └── demo.py       # Demo app scaffolding
├── voice/            # LiveKit integration
│   ├── __init__.py
│   ├── worker.py     # Voice agent wrapper
│   └── transcriber.py
└── tui/              # Textual interface
    ├── __init__.py
    ├── app.py        # Main Textual app
    ├── widgets/      # TUI components
    └── commands.py   # Command bar logic

fixtures/
└── demo_app/         # Test web app for browser automation
    ├── index.html
    └── styles.css

tests/
└── generated/        # Auto-generated test fixtures
```

## Async Strategy

- Use `asyncio` throughout—no threading
- Playwright context manager pattern for browser lifecycle
- LiveKit agent with custom `AudioInput` and `Transcription` adapters
- Textual `BackgroundTask` for long-running workers

## Error Handling

- All worker exceptions logged with context
- Graceful degradation when LiveKit unavailable (text-only mode)
- Queue full scenarios handled with timeout-based drops

## Testing Strategy

- Unit tests: worker logic in isolation
- Integration tests: full event bus pipeline
- End-to-end: Textual TUI + browser automation via pytest-playwright
- Property-based tests for event serialization