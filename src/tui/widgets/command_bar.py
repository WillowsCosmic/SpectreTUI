"""Command bar widget for TUI text input."""

from textual.message import Message
from textual.widgets import Input, Static


class CommandBar(Static):
    """A widget for entering and displaying commands."""

    class CommandReceived(Message):
        """Message sent when a command is submitted."""

        def __init__(self, command: str) -> None:
            super().__init__()
            self.command = command

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.input = Input(
            placeholder="Enter command (navigate, click, type, diagnose, export_test, help)...",
            id="command-input",
        )

    def compose(self):
        """Compose the command bar layout."""
        yield self.input

    def on_mount(self):
        """Focus the input on mount."""
        self.input.focus()

    def on_input_submitted(self, event: Input.Submitted):
        """Handle command submission."""
        command = event.value.strip()
        if command:
            self.post_message(self.CommandReceived(command))
            self.input.value = ""
