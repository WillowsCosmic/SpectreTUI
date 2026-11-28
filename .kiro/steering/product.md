# Product Steering Document

## Vision

Build a voice-enabled browser that allows users to interact with web applications through natural conversation, while maintaining a fallback text interface for offline or privacy-conscious use.

## Core Principles

- **Voice-First, Text-Always**: Primary interaction is voice via LiveKit, but text input in Textual TUI must work identically for all functionality
- **Decoupled Architecture**: Voice processing, browser automation, and UI must operate independently via message queues
- **Privacy by Default**: Zero microphone requirement option—text interface works without any external API credentials
- **Type-Safe Communication**: All inter-worker communication uses Pydantic models over JSON

## User Scenarios

1. **Voice Command**: User speaks "search for Python documentation" → LiveKit processes voice → Browser worker navigates to docs.python.org
2. **Text Command**: User types in TUI "search for Python documentation" → Same browser workflow executes without LiveKit
3. **Telemetry Streaming**: Browser actions (navigation, DOM changes) emit telemetry events consumed by voice worker for contextual awareness

## Scope Boundaries

### In Scope (MVP)
- Async browser automation with Playwright
- LiveKit voice agent with transcription
- Textual TUI with command bar and output display
- JSON event bus between components
- Demo application for testing

### Out of Scope (MVP)
- User authentication flows
- Persistent state or session storage
- Multiple browser tabs/windows
- Speech synthesis (TTS) output—text only for now

## Success Metrics

- Voice commands execute within 3 seconds end-to-end
- Text commands execute within 1 second
- Graceful degradation when LiveKit unavailable
- Full test coverage for event bus and worker communication