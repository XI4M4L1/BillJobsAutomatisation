"""Safe Windows desktop helpers for BillJobs GUI automation.

This module deliberately does not guess screen coordinates or click business
records. It only locates and focuses the real BillJobs window. Navigation and
PDF export will be added after the workstation layout is calibrated.
"""
from __future__ import annotations

import logging
import platform
from typing import Any

logger = logging.getLogger(__name__)


def check_windows_environment() -> None:
    if platform.system() != "Windows":
        raise RuntimeError(
            "BillJobs desktop automation must run on its Windows workstation."
        )


def configure_safety() -> Any:
    """Enable PyAutoGUI's corner fail-safe and a small delay between actions."""
    check_windows_environment()
    try:
        import pyautogui
    except ImportError as exc:
        raise RuntimeError(
            "Install dependencies with: python -m pip install -r requirement.txt"
        ) from exc

    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.3
    return pyautogui


def list_windows() -> list[dict[str, Any]]:
    """Return visible titled windows and their current geometry."""
    check_windows_environment()
    try:
        import pygetwindow
    except ImportError as exc:
        raise RuntimeError(
            "pygetwindow is missing. Reinstall requirements from requirement.txt."
        ) from exc

    windows = []
    for window in pygetwindow.getAllWindows():
        title = (window.title or "").strip()
        if not title:
            continue
        windows.append(
            {
                "title": title,
                "left": window.left,
                "top": window.top,
                "width": window.width,
                "height": window.height,
                "visible": window.visible,
                "minimized": window.isMinimized,
            }
        )
    return windows


def activate_billjobs_window(window_title: str):
    """Activate a uniquely matched BillJobs window without clicking its contents."""
    check_windows_environment()
    if not window_title.strip():
        raise ValueError("The BillJobs window title cannot be empty.")

    try:
        import pygetwindow
    except ImportError as exc:
        raise RuntimeError(
            "pygetwindow is missing. Reinstall requirements from requirement.txt."
        ) from exc

    matches = pygetwindow.getWindowsWithTitle(window_title)
    if not matches:
        available = ", ".join(item["title"] for item in list_windows())
        raise RuntimeError(
            f"No window contains {window_title!r}. Available windows: {available}"
        )
    if len(matches) > 1:
        titles = [window.title for window in matches]
        raise RuntimeError(
            f"Several windows match {window_title!r}: {titles}. Use a more precise title."
        )

    window = matches[0]
    if window.isMinimized:
        window.restore()
    window.activate()
    configure_safety()
    logger.info(
        "BillJobs window activated: %s (%s, %s, %sx%s)",
        window.title,
        window.left,
        window.top,
        window.width,
        window.height,
    )
    return window


def inspect_billjobs_window(window_title: str) -> None:
    """List desktop windows, then activate the requested BillJobs window."""
    for item in list_windows():
        logger.info(
            "Window: %r | position=(%s,%s) | size=%sx%s | visible=%s | minimized=%s",
            item["title"],
            item["left"],
            item["top"],
            item["width"],
            item["height"],
            item["visible"],
            item["minimized"],
        )
    activate_billjobs_window(window_title)
    print(f"Fenêtre activée : {window_title}")
    print("Sécurité PyAutoGUI : FAILSAFE actif (placer la souris dans un coin pour arrêter).")
    print("Aucun clic ni export n'a été effectué.")
