"""Visual invoice-row detection for BillJobs (dry-run only).

Captures the BillJobs window itself and uses Tesseract OCR. This module never clicks.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


INVOICE_PATTERN = re.compile(r"^(FcA|FcV)$", re.IGNORECASE)


@dataclass(frozen=True)
class InvoiceRow:
    kind: str
    number: str
    center_x: int
    center_y: int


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


def detect_invoice_rows(window_title: str = "BLUELINE") -> list[InvoiceRow]:
    """OCR the BillJobs window and return candidate rows; never clicks."""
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

    windows = [
        window for window in gw.getAllWindows()
        if window_title.casefold() in window.title.casefold()
    ]
    if not windows:
        raise RuntimeError(
            f"Aucune fenêtre BillJobs contenant {window_title!r} n'a été trouvée."
        )
    if len(windows) > 1:
        titles = ", ".join(repr(window.title) for window in windows)
        raise RuntimeError(
            f"Plusieurs fenêtres correspondent à {window_title!r}: {titles}. "
            "Fermez les fenêtres inutiles pour éviter une mauvaise capture."
        )

    window = windows[0]
    if window.width <= 0 or window.height <= 0:
        raise RuntimeError("La fenêtre BillJobs est minimisée ou ses dimensions sont invalides.")

    try:
        with mss.MSS() as capture:
            bounds = {
                "left": window.left,
                "top": window.top,
                "width": window.width,
                "height": window.height,
            }
            screenshot = capture.grab(bounds)
            image = Image.frombytes("RGB", screenshot.size, screenshot.rgb)
        data = pytesseract.image_to_data(
            image,
            lang="eng",
            config="--psm 6",
            output_type=pytesseract.Output.DICT,
        )
    except pytesseract.TesseractNotFoundError as exc:
        raise RuntimeError(
            "Tesseract OCR n'est pas installé ou absent du PATH. "
            "Installez Tesseract OCR puis relancez cette commande."
        ) from exc

    rows = parse_ocr_words(data)
    # OCR coordinates are relative to the captured window. Convert them to
    # desktop coordinates so a later, separately validated click can use them.
    return [
        InvoiceRow(
            kind=row.kind,
            number=row.number,
            center_x=row.center_x + window.left,
            center_y=row.center_y + window.top,
        )
        for row in rows
    ]
