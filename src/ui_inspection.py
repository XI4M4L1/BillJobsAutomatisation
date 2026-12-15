"""Read-only inspection of BillJobs controls through Windows UI Automation.

This module does not click, type, scroll, or modify BillJobs data.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .automation import check_windows_environment


def inspect_controls(window_title: str, output_path: Path) -> Path:
    """Dump the UI Automation control tree for one uniquely matched window."""
    check_windows_environment()
    try:
        import uiautomation as auto
    except ImportError as exc:
        raise RuntimeError(
            "Windows UI Automation is missing. Run: "
            "python -m pip install -r requirement.txt"
        ) from exc

    if not window_title.strip():
        raise ValueError("The window title cannot be empty.")

    desktop = auto.GetRootControl()
    matches = []
    for control in desktop.GetChildren():
        try:
            name = str(control.Name or "")
            kind = str(control.ControlTypeName or "")
            if window_title.casefold() in name.casefold() and "Window" in kind:
                matches.append(control)
        except Exception:
            continue

    if not matches:
        raise RuntimeError(
            f"No UI Automation window contains {window_title!r}. "
            "The application may not expose its controls through Windows UI Automation."
        )
    if len(matches) > 1:
        names = [str(item.Name) for item in matches]
        raise RuntimeError(f"Several windows match {window_title!r}: {names}")

    lines: list[str] = []
    visited = 0
    max_nodes = 2500
    max_depth = 12

    def read_property(control: Any, property_name: str, default: str = "") -> str:
        try:
            value = getattr(control, property_name)
            return str(value if value is not None else default).replace("\\n", " ")
        except Exception:
            return default

    def walk(control: Any, depth: int) -> None:
        nonlocal visited
        if visited >= max_nodes:
            return
        visited += 1
        indent = "  " * depth
        name = read_property(control, "Name")
        kind = read_property(control, "ControlTypeName")
        automation_id = read_property(control, "AutomationId")
        bounds = read_property(control, "BoundingRectangle")
        lines.append(
            f"{indent}{kind} | name={name!r} | automation_id={automation_id!r} "
            f"| bounds={bounds}"
        )
        if depth >= max_depth:
            return
        try:
            children = control.GetChildren()
        except Exception:
            return
        for child in children:
            walk(child, depth + 1)

    walk(matches[0], 0)
    if visited >= max_nodes:
        lines.append(f"... sortie limitée à {max_nodes} contrôles ...")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\\n".join(lines) + "\\n", encoding="utf-8")
    return output_path
