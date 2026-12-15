"""Visual invoice-row detection for BillJobs (dry-run only).

Uses Tesseract OCR on a desktop screenshot. This module never clicks.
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


def detect_invoice_rows() -> list[InvoiceRow]:
    """OCR the current primary screen and return candidate invoice rows."""
    try:
        import mss
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError(
            "Dépendances OCR absentes. Installez-les avec : "
            "python -m pip install mss pytesseract Pillow"
        ) from exc

    try:
        with mss.mss() as capture:
            monitor = capture.monitors[1]
            screenshot = capture.grab(monitor)
            image = Image.frombytes("RGB", screenshot.size, screenshot.rgb)
        data = pytesseract.image_to_data(
            image, lang="eng", config="--psm 6",
            output_type=pytesseract.Output.DICT,
        )
    except pytesseract.TesseractNotFoundError as exc:
        raise RuntimeError(
            "Tesseract OCR n'est pas installé ou absent du PATH. "
            "Installez Tesseract OCR puis relancez cette commande."
        ) from exc

    return parse_ocr_words(data)
