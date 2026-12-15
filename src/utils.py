"""Shared helpers for safe PDF export organization."""
from pathlib import Path
import re
import shutil

_INVALID_FILENAME = re.compile(r'[<>:"/\\\\|?*\\x00-\\x1f]')

def safe_name(value: str) -> str:
    """Return a Windows-safe folder/file name."""
    name = _INVALID_FILENAME.sub("_", str(value)).strip().rstrip(". ")
    name = re.sub(r"\\s+", " ", name)
    if not name or name in {".", ".."}:
        raise ValueError("A client/reference name cannot be empty or invalid")
    return name[:150]

def is_pdf(path: Path) -> bool:
    """Check that a file exists and starts with the PDF signature."""
    try:
        if not path.is_file() or path.stat().st_size < 8:
            return False
        with path.open("rb") as stream:
            return stream.read(5) == b"%PDF-"
    except OSError:
        return False

def copy_pdf(source: Path, destination: Path) -> Path:
    """Copy a valid PDF without overwriting an existing file."""
    if not is_pdf(source):
        raise ValueError(f"Not a valid PDF file: {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    target = destination
    if target.exists():
        stem, suffix, index = target.stem, target.suffix, 2
        while target.exists():
            target = target.with_name(f"{stem}_{index}{suffix}")
            index += 1
    shutil.copy2(source, target)
    return target
