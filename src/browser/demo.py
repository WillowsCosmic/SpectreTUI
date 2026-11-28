"""Demo application server for browser testing."""

import asyncio
import os
from http.server import HTTPServer, SimpleHTTPRequestHandler


class DemoAppServer:
    """Simple HTTP server for serving the demo app."""

    def __init__(self, host: str = "127.0.0.1", port: int = 8765):
        self.host = host
        self.port = port
        self.server: HTTPServer | None = None
        self.thread: asyncio.Thread | None = None

    @property
    def url(self) -> str:
        """Get the demo app URL."""
        return f"http://{self.host}:{self.port}"

    def start(self) -> None:
        """Start the demo app server."""
        os.chdir(os.path.dirname(__file__))

        class DemoHandler(SimpleHTTPRequestHandler):
            def log_message(self, format, *args):
                pass  # Suppress logging

        self.server = HTTPServer((self.host, self.port), DemoHandler)
        self.thread = self.server.serve_forever()

    def stop(self) -> None:
        """Stop the demo app server."""
        if self.server:
            self.server.shutdown()
            self.server = None
