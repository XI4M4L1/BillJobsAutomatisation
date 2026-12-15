"""Windows desktop automation entry point.

BillJobs screen navigation is isolated here. Exact menu labels, window title and
export-dialog controls must be confirmed on the target workstation first.
No API, ODBC or network integration is used.
"""
from __future__ import annotations
import logging
import platform

logger = logging.getLogger(__name__)

def check_windows_environment() -> None:
    if platform.system() != "Windows":
        raise RuntimeError("BillJobs desktop automation must run on its Windows workstation.")

def connect_to_billjobs(window_title: str):
    """Attach to the BillJobs window using Windows UI Automation."""
    check_windows_environment()
    try:
        from pywinauto import Application
    except ImportError as exc:
        raise RuntimeError("Install dependencies with: pip install -r requirement.txt") from exc
    app = Application(backend="uia").connect(title_re=window_title, timeout=15)
    window = app.top_window()
    window.set_focus()
    logger.info("Connected to BillJobs window: %s", window.window_text())
    return app, window

def inspect_billjobs_window(window_title: str) -> None:
    """Print UI controls so selectors can be configured from the real workstation."""
    _, window = connect_to_billjobs(window_title)
    window.print_control_identifiers()
