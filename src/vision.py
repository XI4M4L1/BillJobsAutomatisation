"""Visual invoice-row detection for any BillJobs client/dossier (dry-run only).

No client name, dossier number, or customer-specific window title is used.
The detector searches visible windows for the stable BillJobs dossier-table
labels, then OCRs only the uniquely identified window. It never clicks.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


INVOICE_PATTERN = re.compile(r"^(FcA|FcV)$", re.IGNORECASE)
# Stable interface labels, independent of the current client and dossier.
WINDOW_ANCHORS = ("piece", "fichier")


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


def detect_invoice_rows() -> list[InvoiceRow]:
    """Find the unique visible BillJobs dossier window and detect FcA/FcV rows."""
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
        if window.title.strip() and not window.isMinimized
        and window.width >= 400 and window.height >= 300
    ]
    if not windows:
        raise RuntimeError("Aucune fenêtre visible assez grande pour inspecter BillJobs.")

    try:
        candidates = []
        with mss.MSS() as capture:
            for window in windows:
                data, text = _ocr_window(window, capture, pytesseract, Image)
                if all(anchor in text for anchor in WINDOW_ANCHORS):
                    candidates.append((window, data))
    except pytesseract.TesseractNotFoundError as exc:
        raise RuntimeError(
            "Tesseract OCR est absent du PATH. Ajoutez son dossier au PATH "
            "avant de relancer la commande."
        ) from exc

    if not candidates:
        raise RuntimeError(
            "Aucune fenêtre ne présente les repères stables 'Pièce' et 'Fichier'. "
            "Affichez au premier plan le dossier BillJobs avec sa liste de pièces visible."
        )
    if len(candidates) > 1:
        titles = [window.title for window, _ in candidates]
        raise RuntimeError(
            "Plusieurs fenêtres ressemblent à un dossier BillJobs. "
            "Laissez ouvert uniquement le dossier à analyser. Fenêtres : "
            + " | ".join(titles)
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
