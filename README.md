# 🎭 Kiroween Voice Browser

**Voice-Controlled Browser & Terminal Necromancer** — *Kiroween 2026 Frankenstein Category*

> *"I am become death, the destroyer of blockers..."* — Your friendly neighborhood browser necromancer

## 🎯 Target Audience & Value Proposition

**For developers** who want to:
- Test web applications with voice commands (no keyboard required)
- Debug z-index overlays and blocking elements with `exorcise`
- Export Playwright tests with a single command
- Work offline with text fallback when LiveKit is unavailable

**For teams** who want:
- Voice-driven QA workflows
- Automatic test generation from live browser sessions
- Real-time DOM inspection in the terminal
- Type-safe async event bus between components

---

## 🏗️ Architecture Overview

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

### Core Components

| Component | Purpose | Tech |
|-----------|---------|------|
| **VoiceWorker** | WebRTC voice transcription | LiveKit Agents |
| **BrowserWorker** | Playwright Chromium automation | Playwright |
| **TextualTUI** | Terminal UI with 3-pane layout | Textual |
| **EventBus** | Typed async queue-based IPC | asyncio.Queue |

### Command Vocabulary

- `navigate <url>` - Navigate to a URL
- `click <selector>` - Click an element by CSS selector
- `type <text> in <selector>` - Type text into an element
- `diagnose` - Print browser state (overlays, disabled elements, errors)
- `export_test` - Export current page as pytest-playwright test
- `exorcise` - Neutralize pointer-blocking overlays and click `#complete-purchase`
- `help` - Show available commands

---

## 🚀 Quick Start

```bash
# 1. Activate virtual environment
source .venv/bin/activate

# 2. Start the demo app on port 8765
cd fixtures/demo_app
python -m http.server 8765 &

# 3. Launch Kiroween
cd ../..
.venv/bin/python -m src.main

# 4. Try the 4-step demo (type these in the command bar):
#    navigate to http://localhost:8765
#    diagnose
#    exorcise
#    export_test
```

### First-Time Setup

```bash
# Install dependencies
uv sync

# Install Playwright Chromium
.venv/bin/python -m playwright install chromium
```

---

## 🧪 Development & Testing

### Lint & Type Check

```bash
.venv/bin/python -m ruff check src/ tests/
.venv/bin/python -m mypy src/ tests/
```

### Run Tests

```bash
# All tests
.venv/bin/python -m pytest

# Unit tests only
.venv/bin/python -m pytest tests/unit/

# Integration tests
.venv/bin/python -m pytest tests/integration/
```

### E2E Tests

```bash
.venv/bin/python -m pytest tests/ -m e2e --browser chromium
```

---

## 📁 Project Structure

```
src/
├── ipc/           # Event models + async queue bus
│   ├── models.py  # Pydantic event types (9 command types, 6 telemetry types)
│   └── bus.py     # EventBus + CommandParser
├── browser/       # Playwright automation
│   └── worker.py  # BrowserWorker (handles 9 command types)
├── voice/         # LiveKit integration
│   └── worker.py  # VoiceWorker (WebRTC with text fallback)
└── tui/           # Textual interface
    ├── app.py     # Main App with 3-pane layout
    └── widgets/   # CommandBar, OutputLog

fixtures/demo_app/  # Test web app (Kiroween Pro Checkout with planted bugs)

tests/
├── unit/          # pytest unit tests (72 tests passing)
├── integration/   # Worker interaction tests
└── generated/     # Auto-generated pytest-playwright tests

.kiro/
├── specs/         # Requirements, Design, Tasks (EARS patterns)
├── steering/      # Product, Tech, Structure steering docs
└── hooks/         # Agent hooks (auto-triggered workflows)
```

---

## 🛠️ How This Project Was Built (Kiro Specs)

### Spec-Driven Development

This project was built using **Kiro Specs** - a structured requirements → design → implementation workflow:

1. **Requirements** (`.kiro/specs/kiroween-voice-browser/requirements.md`)
   - 7 functional requirements with EARS patterns
   - 11 out-of-scope items for clear scope boundaries
   - INCOSE quality rules (testable, positive, no escape clauses)

2. **Design** (`.kiro/specs/kiroween-voice-browser/design.md`)
   - Architecture diagram (ASCII)
   - 10 correctness properties (verified via property-based tests)
   - Module breakdown with interfaces
   - Error handling strategy

3. **Tasks** (`.kiro/specs/kiroween-voice-browser/tasks.md`)
   - 19 ordered implementation waves
   - 9 phases from project setup to final e2e tests
   - Traceability to requirements

### Steering Docs

| File | Purpose |
|------|---------|
| `.kiro/steering/product.md` | Vision, principles, user scenarios |
| `.kiro/steering/tech.md` | Python 3.12, uv, textual, playwright, livekit-agents |
| `.kiro/steering/structure.md` | Directory layout, module responsibilities |

### Agent Hooks

Custom hooks trigger workflows automatically:

```json
{
  "hooks": [{
    "name": "Run Tests on Save",
    "trigger": "PostFileSave",
    "action": { "type": "command", "command": ".venv/bin/python -m pytest" }
  }]
}
```

---

## 📄 License

MIT License
