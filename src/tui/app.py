"""Main Textual application for the voice browser."""

from textual.app import App, ComposeResult
from textual.containers import Vertical
from textual.widgets import Footer, Header, Static, TabbedContent, TabPane

from ..ipc.bus import CommandParser
from ..ipc.models import (
    BrowserCommand,
    BrowserCommandType,
    SystemErrorEvent,
    SystemReadyEvent,
    SystemStatusEvent,
    TelemetryEvent,
)
from .widgets.command_bar import CommandBar
from .widgets.output_log import OutputLog


class VoiceBrowserApp(App):
    """Main application class for the Textual TUI."""

    CSS = """
    Screen {
        layout: vertical;
    }

    #header {
        height: 3;
        dock: top;
    }

    #main-container {
        height: 1fr;
        layout: vertical;
    }

    #tabs {
        height: 1fr;
    }

    #command-input {
        height: 3;
        margin: 1;
        background: #222;
    }

    #output-log {
        height: 1fr;
        overflow-y: scroll;
        border: solid #666;
        margin: 1;
        padding: 1;
    }

    #dom-inspector {
        height: 1fr;
        overflow-y: scroll;
        border: solid #666;
        margin: 1;
        padding: 1;
    }

    #pytest-viewer {
        height: 1fr;
        overflow-y: scroll;
        border: solid #666;
        margin: 1;
        padding: 1;
    }
    """

    TITLE = "Kiroween Voice Browser"
    SUB_TITLE = "Voice + Text Browser Control"

    def __init__(
        self, event_bus=None, command_queue=None, telemetry_queue=None, *args, **kwargs
    ):
        super().__init__(*args, **kwargs)
        self.event_bus = event_bus
        self.command_queue = command_queue
        self.telemetry_queue = telemetry_queue
        self.command_parser = CommandParser()
        self.output_log = OutputLog(id="output-log")
        self.dom_inspector = Static(id="dom-inspector")
        self.pytest_viewer = Static(id="pytest-viewer")
        self.status_bar = Static(id="status-bar")
        self.command_bar = CommandBar(id="command-bar")

    def compose(self) -> ComposeResult:
        """Compose the app layout."""
        yield Header()
        yield self.status_bar
        with Vertical(id="main-container"):
            with TabbedContent(id="tabs"):
                with TabPane("Command/Transcript", id="tab-command"):
                    yield self.command_bar
                    yield self.output_log
                with TabPane("DOM/Console", id="tab-dom"):
                    yield self.dom_inspector
                with TabPane("Generated Tests", id="tab-tests"):
                    yield self.pytest_viewer
        yield Footer()

    def on_mount(self) -> None:
        """Handle app mount."""
        self.log_message("Application started", "system")
        self.log_message("Use command bar to enter text commands", "system")
        self.update_status("Ready")

    def on_command_bar_command_received(
        self, event: CommandBar.CommandReceived
    ) -> None:
        """Handle command bar command events."""
        command = event.command
        self.log_message(f"Received: {command}", "input")

        try:
            intent, params = self.command_parser.parse(command)
        except ValueError as e:
            self.log_message(f"Error: {str(e)}", "error")
            return

        # Create BrowserCommand from parsed intent
        browser_cmd = BrowserCommand(
            command_type=self._intent_to_command_type(intent),
            **params,
        )

        self.log_message(f"Parsed: {intent} -> {params}", "system")

        # Send to command queue
        if self.command_queue:
            import asyncio

            asyncio.create_task(self.command_queue.put(browser_cmd))

    def _intent_to_command_type(self, intent: str) -> BrowserCommandType:
        """Convert intent string to BrowserCommandType."""
        mapping = {
            "navigate": BrowserCommandType.NAVIGATE,
            "click": BrowserCommandType.CLICK,
            "type": BrowserCommandType.TYPE,
            "diagnose": BrowserCommandType.DIAGNOSE,
            "export_test": BrowserCommandType.EXPORT_TEST,
            "exorcise": BrowserCommandType.EXORCISE,
            "help": BrowserCommandType.HELP,
        }
        return mapping.get(intent, BrowserCommandType.NAVIGATE)

    def on_telemetry(self, event: TelemetryEvent) -> None:
        """Handle telemetry events."""
        self.log_message(f"[{event.telemetry_type.value}] {event.message}", "telemetry")

        # Update status bar for important events
        if event.telemetry_type.value == "navigation_complete":
            if event.details and "url" in event.details:
                self.update_status(f"URL: {event.details['url']}")
        elif event.telemetry_type.value == "error":
            self.update_status(f"Error: {event.message}", "error")
        elif event.telemetry_type.value == "browser_restart":
            self.update_status("Browser restarting...", "warning")

    def on_system_ready(self, event: SystemReadyEvent) -> None:
        """Handle system ready event."""
        self.log_message("System ready - all workers initialized", "system")
        self.update_status("Ready - all systems operational")

    def on_system_error(self, event: SystemErrorEvent) -> None:
        """Handle system error event."""
        self.log_message(
            f"System error: {event.error_type} - {event.error_message}", "error"
        )
        self.update_status(f"Error: {event.error_message}", "error")

    def on_system_status(self, event: SystemStatusEvent) -> None:
        """Handle system status event."""
        self.log_message(
            f"Status: {event.status} ({event.progress * 100:.0f}%)", "system"
        )

    def log_message(self, message: str, category: str = "info") -> None:
        """Log a message to the output log."""
        self.output_log.append(message, category)

    def update_status(self, message: str, severity: str = "info") -> None:
        """Update the status bar."""
        colors = {
            "info": "#88ff88",
            "warning": "#ffff88",
            "error": "#ff8888",
        }
        color = colors.get(severity, "#ffffff")
        self.status_bar.update(f"[{color}]{message}[/{color}]")

    def action_help(self) -> None:
        """Show help information."""
        self.log_message("=== AVAILABLE COMMANDS ===", "system")
        self.log_message("navigate <url>      - Navigate to a URL", "system")
        self.log_message(
            "click <selector>    - Click an element by CSS selector", "system"
        )
        self.log_message(
            "type <text> in <selector> - Type text into an element", "system"
        )
        self.log_message(
            "diagnose            - Print browser state and detect issues", "system"
        )
        self.log_message(
            "export_test         - Export current page as a pytest test", "system"
        )
        self.log_message(
            "exorcise            - Neutralize blockers and complete purchase", "system"
        )
        self.log_message("help                - Show this help message", "system")
        self.log_message("==========================", "system")

    def action_quit(self) -> None:
        """Quit the application."""
        self.exit()
