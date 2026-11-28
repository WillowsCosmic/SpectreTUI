"""Browser worker for Playwright automation."""

import asyncio
from pathlib import Path
from typing import Optional

from playwright.async_api import Page, async_playwright
from playwright.async_api import async_playwright

from ..ipc.models import (
    BrowserCommand,
    BrowserCommandType,
    TelemetryEvent,
    TelemetryEventType,
)


class BrowserWorker:
    """Worker that manages Playwright browser automation."""

    def __init__(
        self,
        command_queue: asyncio.Queue[BrowserCommand],
        telemetry_queue: asyncio.Queue[TelemetryEvent],
    ):
        self._command_queue = command_queue
        self._telemetry_queue = telemetry_queue
        self.browser = None
        self.context = None
        self.page = None
        self._running = False
        self._timeout_ms = 30000  # Default 30 second timeout

    async def start(self) -> None:
        """Start the browser worker."""
        self._running = True
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=False)
        self.context = await self.browser.new_context()
        self.page = await self.context.new_page()

        # Set up event handlers
        self.page.on(
            "domcontentloaded", lambda p: asyncio.create_task(self._on_navigation(p))
        )
        self.page.on("load", lambda p: asyncio.create_task(self._on_load(p)))
        self.page.on("console", self._on_console)
        self.page.on("requestfailed", self._on_request_failed)

        # Start command handler
        asyncio.create_task(self._handle_commands())

    async def stop(self) -> None:
        """Stop the browser worker."""
        self._running = False
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    async def _handle_commands(self) -> None:
        """Handle commands from the queue."""
        while self._running:
            try:
                command = await asyncio.wait_for(self._command_queue.get(), timeout=1.0)
                await self._execute_command(command)
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break

    async def _execute_command(self, command: BrowserCommand) -> None:
        """Execute a browser command."""
        telemetry = TelemetryEvent(
            telemetry_type=TelemetryEventType.UPDATE,
            message=f"Executing {command.command_type.value}",
            source="browser_worker",
        )
        await self._emit_telemetry(telemetry)

        try:
            if command.command_type == BrowserCommandType.NAVIGATE:
                await self._navigate(command.target_url)
            elif command.command_type == BrowserCommandType.CLICK:
                await self._click(command.selector)
            elif command.command_type == BrowserCommandType.TYPE:
                await self._type_text(command.selector, command.text)
            elif command.command_type == BrowserCommandType.SCROLL:
                await self._scroll(command.x_offset, command.y_offset)
            elif command.command_type == BrowserCommandType.EVALUATE:
                await self._evaluate(command.script)
            elif command.command_type == BrowserCommandType.GET_PAGE_INFO:
                await self._get_page_info()
            elif command.command_type == BrowserCommandType.DIAGNOSE:
                await self._diagnose()
            elif command.command_type == BrowserCommandType.EXPORT_TEST:
                await self._export_test()
            elif command.command_type == BrowserCommandType.HELP:
                await self._show_help()
            else:
                telemetry = TelemetryEvent(
                    telemetry_type=TelemetryEventType.ERROR,
                    message=f"Unknown command type: {command.command_type}",
                    severity="error",
                )
                await self._emit_telemetry(telemetry)
        except Exception as e:
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.ERROR,
                message=str(e),
                severity="error",
            )
            await self._emit_telemetry(telemetry)

    async def _navigate(self, url: Optional[str]) -> None:
        """Navigate to a URL."""
        if not url:
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.ERROR,
                message="Navigate command requires a URL",
                severity="error",
            )
            await self._emit_telemetry(telemetry)
            return

        telemetry = TelemetryEvent(
            telemetry_type=TelemetryEventType.NAVIGATION_START,
            message=f"Navigating to {url}",
        )
        await self._emit_telemetry(telemetry)

        try:
            await self.page.goto(url, timeout=self._timeout_ms)
            await self._emit_navigation_complete(
                str(self.page.url), str(self.page.title())
            )
        except Exception as e:
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.ERROR,
                message=f"Navigation failed: {str(e)}",
                severity="error",
            )
            await self._emit_telemetry(telemetry)

    async def _click(self, selector: Optional[str]) -> None:
        """Click an element by CSS selector."""
        if not selector:
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.ERROR,
                message="Click command requires a CSS selector",
                severity="error",
            )
            await self._emit_telemetry(telemetry)
            return

        telemetry = TelemetryEvent(
            telemetry_type=TelemetryEventType.UPDATE,
            message=f"Clicking element: {selector}",
        )
        await self._emit_telemetry(telemetry)

        try:
            element = self.page.locator(selector)
            await element.wait_for_state(state="attached", timeout=self._timeout_ms)
            await element.click(timeout=self._timeout_ms)
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.UPDATE,
                message=f"Clicked element: {selector}",
            )
            await self._emit_telemetry(telemetry)
        except Exception as e:
            if "Timeout" in str(type(e).__name__):
                telemetry = TelemetryEvent(
                    telemetry_type=TelemetryEventType.SELECTOR_TIMEOUT,
                    message=f"Selector '{selector}' timed out after {self._timeout_ms}ms",
                    severity="error",
                    details={"selector": selector, "timeout_ms": self._timeout_ms},
                )
            else:
                telemetry = TelemetryEvent(
                    telemetry_type=TelemetryEventType.ERROR,
                    message=f"Click failed: {str(e)}",
                    severity="error",
                )
            await self._emit_telemetry(telemetry)

    async def _type_text(self, selector: Optional[str], text: Optional[str]) -> None:
        """Type text into an element by CSS selector."""
        if not selector:
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.ERROR,
                message="Type command requires a CSS selector",
                severity="error",
            )
            await self._emit_telemetry(telemetry)
            return

        if not text:
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.ERROR,
                message="Type command requires text content",
                severity="error",
            )
            await self._emit_telemetry(telemetry)
            return

        telemetry = TelemetryEvent(
            telemetry_type=TelemetryEventType.UPDATE,
            message=f"Typing into {selector}: {text}",
        )
        await self._emit_telemetry(telemetry)

        try:
            element = self.page.locator(selector)
            await element.wait_for_state(state="attached", timeout=self._timeout_ms)
            await element.fill(text, timeout=self._timeout_ms)
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.UPDATE,
                message=f"Typed into element: {selector}",
            )
            await self._emit_telemetry(telemetry)
        except Exception as e:
            if "Timeout" in str(type(e).__name__):
                telemetry = TelemetryEvent(
                    telemetry_type=TelemetryEventType.SELECTOR_TIMEOUT,
                    message=f"Selector '{selector}' timed out after {self._timeout_ms}ms",
                    severity="error",
                    details={"selector": selector, "timeout_ms": self._timeout_ms},
                )
            else:
                telemetry = TelemetryEvent(
                    telemetry_type=TelemetryEventType.ERROR,
                    message=f"Type failed: {str(e)}",
                    severity="error",
                )
            await self._emit_telemetry(telemetry)

    async def _scroll(self, x_offset: Optional[int], y_offset: Optional[int]) -> None:
        """Scroll the page."""
        if x_offset is None and y_offset is None:
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.ERROR,
                message="Scroll command requires at least one offset",
                severity="error",
            )
            await self._emit_telemetry(telemetry)
            return

        telemetry = TelemetryEvent(
            telemetry_type=TelemetryEventType.UPDATE,
            message=f"Scrolling by {x_offset or 0}, {y_offset or 0}",
        )
        await self._emit_telemetry(telemetry)

        try:
            if x_offset is not None:
                await self.page.evaluate(f"window.scrollBy({x_offset}, 0)")
            if y_offset is not None:
                await self.page.evaluate(f"window.scrollBy(0, {y_offset})")
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.UPDATE,
                message=f"Scrolled by {x_offset or 0}, {y_offset or 0}",
            )
            await self._emit_telemetry(telemetry)
        except Exception as e:
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.ERROR,
                message=f"Scroll failed: {str(e)}",
                severity="error",
            )
            await self._emit_telemetry(telemetry)

    async def _evaluate(self, script: Optional[str]) -> None:
        """Execute JavaScript code."""
        if not script:
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.ERROR,
                message="Evaluate command requires JavaScript code",
                severity="error",
            )
            await self._emit_telemetry(telemetry)
            return

        telemetry = TelemetryEvent(
            telemetry_type=TelemetryEventType.UPDATE,
            message=f"Evaluating: {script[:50]}...",
        )
        await self._emit_telemetry(telemetry)

        try:
            result = await self.page.evaluate(script)
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.UPDATE,
                message=f"Evaluation result: {result}",
                details={"result": str(result)},
            )
            await self._emit_telemetry(telemetry)
        except Exception as e:
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.ERROR,
                message=f"Evaluation failed: {str(e)}",
                severity="error",
            )
            await self._emit_telemetry(telemetry)

    async def _get_page_info(self) -> None:
        """Get current page information."""
        try:
            url = str(self.page.url)
            title = str(self.page.title())
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.UPDATE,
                message=f"Page info: {title} ({url})",
                details={"url": url, "title": title},
            )
            await self._emit_telemetry(telemetry)
        except Exception as e:
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.ERROR,
                message=f"Failed to get page info: {str(e)}",
                severity="error",
            )
            await self._emit_telemetry(telemetry)

    async def _diagnose(self) -> None:
        """Print current browser state including DOM snapshot and error detection."""
        try:
            # Check for z-index overlays
            overlays = await self.page.evaluate("""
                () => {
                    const elements = document.querySelectorAll('*');
                    const overlays = [];
                    elements.forEach(el => {
                        const style = window.getComputedStyle(el);
                        if (style.zIndex > 100 && style.display !== 'none') {
                            const rect = el.getBoundingClientRect();
                            if (rect.width > 0 && rect.height > 0) {
                                overlays.push({
                                    tag: el.tagName.toLowerCase(),
                                    id: el.id,
                                    class: el.className,
                                    rect: { x: rect.x, y: rect.y, width: rect.width, height: rect.height }
                                });
                            }
                        }
                    });
                    return overlays.slice(0, 5); // Limit to 5 overlays
                }
            """)

            # Check for disabled elements
            disabled = await self.page.evaluate("""
                () => {
                    const elements = document.querySelectorAll('[disabled], [aria-disabled="true"]');
                    return Array.from(elements).slice(0, 10).map(el => ({
                        tag: el.tagName.toLowerCase(),
                        id: el.id,
                        class: el.className,
                        disabled: el.hasAttribute('disabled'),
                        ariaDisabled: el.getAttribute('aria-disabled')
                    }));
                }
            """)

            # Get console errors
            console_errors = await self.page.evaluate("""
                () => {
                    return window.__console_errors || [];
                }
            """)

            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.UPDATE,
                message="Diagnosis complete",
                details={
                    "url": str(self.page.url),
                    "title": str(self.page.title()),
                    "overlays": overlays,
                    "disabled_elements": disabled,
                    "console_errors": console_errors,
                },
            )
            await self._emit_telemetry(telemetry)
        except Exception as e:
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.ERROR,
                message=f"Diagnosis failed: {str(e)}",
                severity="error",
            )
            await self._emit_telemetry(telemetry)

    async def _export_test(self) -> None:
        """Export current page state for testing into tests/generated/."""
        import re
        import time
        import uuid

        try:
            # Generate test file name
            test_name = f"test_page_{int(time.time())}_{uuid.uuid4().hex[:8]}.py"
            test_path = (
                Path(__file__).parent.parent.parent / "tests" / "generated" / test_name
            )

            # Get page content
            url = str(self.page.url)
            title = str(self.page.title())
            html = await self.page.content()
            selectors = await self.page.evaluate("""
                () => {
                    const elements = document.querySelectorAll('button, input, a, [href], [id], [class]');
                    return Array.from(elements).slice(0, 20).map(el => ({
                        tag: el.tagName.toLowerCase(),
                        id: el.id || null,
                        class: el.className || null,
                        href: el.href || null,
                        text: el.textContent?.trim().substring(0, 50) || null
                    }));
                }
            """)

            # Sanitize URL to valid Python function name
            # Replace all non-alphanumeric chars with underscore, strip leading/trailing underscores
            test_func_suffix = re.sub(r"[^a-zA-Z0-9_]", "_", url)
            test_func_suffix = test_func_suffix.strip("_")
            # Limit length and ensure no consecutive underscores
            test_func_suffix = re.sub(r"_+", "_", test_func_suffix)[:48]

            # Generate test content
            test_content = f'''"""Auto-generated test for {title}."""

import pytest


@pytest.mark.asyncio
async def test_{test_func_suffix}():
    """Test navigation to {url}."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        try:
            # Navigate to page
            await page.goto("{url}")
            await page.wait_for_load_state("domcontentloaded")

            # Verify page loaded
            assert "{title}" in await page.title()

            # Check for common issues
            disabled = await page.evaluate("""
                () => document.querySelectorAll('[disabled], [aria-disabled="true"]').length
            """)
            if disabled > 0:
                print(f"Warning: Found {{disabled}} disabled elements")

            # Find interactive elements
            selectors = {selectors!r}

            # Add your test assertions here
            # Example:
            # for sel in selectors[:5]:
            #     if sel.get("id"):
            #         element = page.locator("#" + sel["id"])
            #         assert await element.is_visible()

        finally:
            await browser.close()

'''

            # Write test file
            test_path.parent.mkdir(parents=True, exist_ok=True)
            test_path.write_text(test_content)

            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.UPDATE,
                message=f"Test exported to {test_path}",
                details={"path": str(test_path), "url": url, "title": title},
            )
            await self._emit_telemetry(telemetry)
        except Exception as e:
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.ERROR,
                message=f"Export failed: {str(e)}",
                severity="error",
            )
            await self._emit_telemetry(telemetry)

    async def _exorcise(self) -> None:
        """Neutralize pointer-blocking overlays and complete purchase."""
        telemetry = TelemetryEvent(
            telemetry_type=TelemetryEventType.UPDATE,
            message="Exorcising blocker - neutralizing overlays",
        )
        await self._emit_telemetry(telemetry)

        try:
            # Neutralize all pointer-blocking overlays (z-index > 100)
            await self.page.evaluate("""
                () => {
                    const elements = document.querySelectorAll('*');
                    elements.forEach(el => {
                        const style = window.getComputedStyle(el);
                        if (style.zIndex > 100 && style.pointerEvents !== 'none') {
                            el.style.pointerEvents = 'none';
                        }
                    });
                }
            """)

            # Outline the complete-purchase button in neon green
            await self.page.evaluate("""
                () => {
                    const btn = document.querySelector('#complete-purchase');
                    if (btn) {
                        btn.style.outline = '3px solid #39ff14';
                        btn.style.boxShadow = '0 0 20px #39ff14';
                    }
                }
            """)

            # Click the complete purchase button
            element = self.page.locator("#complete-purchase")
            await element.wait_for_state(state="attached", timeout=self._timeout_ms)
            await element.click(timeout=self._timeout_ms)

            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.UPDATE,
                message="Exorcise complete - purchase button clicked",
                details={"button": "#complete-purchase", "action": "clicked"},
            )
            await self._emit_telemetry(telemetry)
        except Exception as e:
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.ERROR,
                message=f"Exorcise failed: {str(e)}",
                severity="error",
            )
            await self._emit_telemetry(telemetry)

    async def _show_help(self) -> None:
        """Display available commands and usage examples."""
        help_text = """
Available Commands:
  navigate <url>     - Navigate to a URL
  click <selector>   - Click an element by CSS selector
  type <text> in <selector> - Type text into an element
  diagnose           - Print browser state and detect issues
  export_test        - Export current page as a pytest test
  exorcise           - Neutralize pointer-blocking overlays and click complete-purchase
  help               - Show this help message

Usage Examples:
  navigate to docs.python.org
  click #submit-button
  type username in #email
  diagnose
  export test data
  exorcise
  help
"""
        telemetry = TelemetryEvent(
            telemetry_type=TelemetryEventType.UPDATE,
            message="Help command",
            details={"help": help_text.strip()},
        )
        await self._emit_telemetry(telemetry)

    async def _emit_telemetry(self, telemetry: TelemetryEvent) -> None:
        """Emit a telemetry event."""
        try:
            await self._telemetry_queue.put(telemetry)
        except asyncio.QueueFull:
            # Queue full, drop oldest
            try:
                self._telemetry_queue.get_nowait()
                self._telemetry_queue.put_nowait(telemetry)
            except asyncio.QueueFull:
                pass

    async def _on_navigation(self, page: Page) -> None:
        """Handle navigation events."""
        telemetry = TelemetryEvent(
            telemetry_type=TelemetryEventType.UPDATE,
            message=f"DOM content loaded: {str(page.url)}",
        )
        await self._emit_telemetry(telemetry)

    async def _on_load(self, page: Page) -> None:
        """Handle page load events."""
        telemetry = TelemetryEvent(
            telemetry_type=TelemetryEventType.NAVIGATION_COMPLETE,
            message=f"Page loaded: {str(page.title())}",
            details={"url": str(page.url), "title": str(page.title())},
        )
        await self._emit_telemetry(telemetry)

    def _on_console(self, msg: "Page.Message") -> None:
        """Handle console messages."""
        if msg.type == "error":
            telemetry = TelemetryEvent(
                telemetry_type=TelemetryEventType.ERROR,
                message=f"Console error: {msg.text}",
                details={"type": msg.type},
            )
            asyncio.create_task(self._emit_telemetry(telemetry))

    def _on_request_failed(self, request: "Page.Request") -> None:
        """Handle failed requests."""
        telemetry = TelemetryEvent(
            telemetry_type=TelemetryEventType.ERROR,
            message=f"Request failed: {request.url}",
            details={"status": request.failure},
        )
        asyncio.create_task(self._emit_telemetry(telemetry))
