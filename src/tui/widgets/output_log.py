"""Output log widget for displaying system messages."""

from textual.widgets import Static


class OutputLog(Static):
    """A widget for displaying scrollable output logs."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.log_entries: list[tuple[str, str]] = []  # (message, category)

    def compose(self):
        """Compose the output log layout."""
        for message, category in self.log_entries[-50:]:  # Show last 50 entries
            yield Static(f"[{category.upper()}] {message}", classes="log-entry")

    def append(self, message: str, category: str = "info") -> None:
        """Add a new entry to the log."""
        self.log_entries.append((message, category))

        # Update display
        self.mount(
            Static(
                f"[{category.upper()}] {message}", classes=f"log-entry log-{category}"
            )
        )

        # Keep only last 100 entries in memory
        if len(self.log_entries) > 100:
            self.log_entries = self.log_entries[-100:]

    def clear(self) -> None:
        """Clear all log entries."""
        self.log_entries.clear()
        self.query(".log-entry").remove()

    def on_mount(self) -> None:
        """Add initial log entry."""
        self.append("Output log initialized", "system")
