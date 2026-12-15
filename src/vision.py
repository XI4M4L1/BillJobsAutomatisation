"""Visual invoice-row detection for any BillJobs client/dossier (dry-run only).

The target application is identified by its Windows process executable, never
by a client name, dossier number, or changing window title. This module never
clicks or exports anything.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import re
from dataclasses import dataclass
from pathlib import PureWindowsPath
from typing import Any


INVOICE_PATTERN = re.compile(r"^(FcA|FcV)$", re.IGNORECASE)
BILLJOBS_EXECUTABLE = "BillJobs.exe"
# Stable interface labels used as a second check after process identification.
WINDOW_ANCHORS = ("piece", "fichier")
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


@dataclass(frozen=True)
class InvoiceRow:
    kind: str
    number: str
    center_x: int
    center_y: int


def _window_process_path(hwnd: int) -> str | None:
    """Return the executable path owning a top-level Windows HWND."""
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    process_id = wintypes.DWORD()
    user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(process_id))
    if not process_id.value:
        return None

    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    handle = kernel32.OpenProcess(
        PROCESS_QUERY_LIMITED_INFORMATION, False, process_id.value
    )
    if not handle:
        return None

    try:
        buffer = ctypes.create_unicode_buffer(32768)
        size = wintypes.DWORD(len(buffer))
        query = kernel32.QueryFullProcessImageNameW
        query.argtypes = (
            wintypes.HANDLE, wintypes.DWORD,
            wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD),
        )
        query.restype = wintypes.BOOL
        if not query(handle, 0, buffer, ctypes.byref(size)):
            return None
        return buffer.value
    finally:
        kernel32.CloseHandle(handle)


def _is_billjobs_window(window: Any) -> bool:
    """Identify BillJobs by its owning executable, not its variable title."""
    hwnd = getattr(window, "_hWnd", None)
    if hwnd is None:
        return False
    path = _window_process_path(int(hwnd))
    return bool(
        path and PureWindowsPath(path).name.casefold()
        == BILLJOBS_EXECUTABLE.casefold()
    )


def parse_ocr_words(data: dict[str, Any]) -> list[InvoiceRow]:
    """Extract FcA/FcV labels and their invoice numbers from OCR word boxes."""
    grouped: dict[tuple[int, int, int], list[dict[str, Any]]] = {}
    count = len(data.get("text", []))
    for index in range(count):
        text = str(data["text"][index]).strip()
        if not text:
            continue
        key = (
            int(data.get("page_num", [1] * count)[index]),
            int(data.get("block_num", [0] * count)[index]),
            int(data.get("line_num", [0] * count)[index]),
        )
        grouped.setdefault(key, []).append({
            "text": text,
            "left": int(data["left"][index]),
            "top": int(data["top"][index]),
            "width": int(data["width"][index]),
            "height": int(data["height"][index]),
        })

    found: list[InvoiceRow] = []
    for words in grouped.values():
        words.sort(key=lambda item: item["left"])
        for index, word in enumerate(words):
            match = INVOICE_PATTERN.fullmatch(word["text"])
            if not match or index + 1 >= len(words):
                continue
            number = re.sub(r"[^0-9]", "", words[index + 1]["text"])
            if not number:
                continue
            found.append(InvoiceRow(
                kind=match.group(1),
                number=number,
                center_x=word["left"] + word["width"] // 2,
                center_y=word["top"] + word["height"] // 2,
            ))
    return sorted(found, key=lambda row: row.center_y)


def _ocr_window(window: Any, capture: Any, pytesseract: Any, image_module: Any):
    """Return OCR data and normalized text for one candidate window."""
    screenshot = capture.grab({
        "left": window.left,
        "top": window.top,
        "width": window.width,
        "height": window.height,
    })
    image = image_module.frombytes("RGB", screenshot.size, screenshot.rgb)
    data = pytesseract.image_to_data(
        image, lang="eng", config="--psm 11",
        output_type=pytesseract.Output.DICT,
    )
    text = " ".join(str(word) for word in data.get("text", []) if str(word).strip())
    normalized = text.casefold().replace("è", "e").replace("é", "e")
    return data, normalized


def detect_invoice_rows(debug: bool = False) -> list[InvoiceRow]:
    """Find the unique BillJobs dossier window and detect FcA/FcV rows."""
    try:
        import mss
        import pygetwindow as gw
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError(
            "Dépendances OCR absentes. Installez-les avec : "
            "python -m pip install mss pytesseract Pillow pygetwindow"
        ) from exc

    try:
        app_windows = [
            window for window in gw.getAllWindows()
            if not window.isMinimized and window.width >= 400
            and window.height >= 300 and _is_billjobs_window(window)
        ]
    except OSError as exc:
        raise RuntimeError(
            "Impossible d'identifier le processus Windows de BillJobs."
        ) from exc

    if not app_windows:
        raise RuntimeError(
            "Aucune fenêtre visible appartenant à BillJobs.exe n'a été trouvée. "
            "Ouvrez BillJobs et affichez le dossier avec sa liste de pièces."
        )

    try:
        candidates = []
        with mss.MSS() as capture:
            for window in app_windows:
                data, text = _ocr_window(window, capture, pytesseract, Image)
                if debug:
                    print(f"\n--- OCR BillJobs : {window.title} ---")
                    for i, token in enumerate(data.get("text", [])):
                        token = str(token).strip()
                        if token:
                            print(f"y={data['top'][i]:4} x={data['left'][i]:4} | {token}")
                if all(anchor in text for anchor in WINDOW_ANCHORS):
                    candidates.append((window, data))
    except pytesseract.TesseractNotFoundError as exc:
        raise RuntimeError(
            "Tesseract OCR est absent du PATH. Ajoutez son dossier au PATH "
            "avant de relancer la commande."
        ) from exc

    if not candidates:
        titles = [window.title for window in app_windows]
        raise RuntimeError(
            "BillJobs.exe est bien identifié, mais aucune de ses fenêtres ne "
            "présente les repères 'Pièce' et 'Fichier'. Vérifiez que le dossier "
            "et sa liste de pièces sont affichés. Fenêtres BillJobs : "
            + " | ".join(titles)
        )
    if len(candidates) > 1:
        titles = [window.title for window, _ in candidates]
        raise RuntimeError(
            "Plusieurs fenêtres de BillJobs contiennent les repères du dossier. "
            "Impossible de choisir sans risque. Fenêtres : " + " | ".join(titles)
        )

    window, data = candidates[0]
    rows = parse_ocr_words(data)
    return [
        InvoiceRow(
            kind=row.kind,
            number=row.number,
            center_x=row.center_x + window.left,
            center_y=row.center_y + window.top,
        )
        for row in rows
    ]
