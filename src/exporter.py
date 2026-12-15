"""Organize already-exported PDFs into Export/Client/Reference."""
from pathlib import Path
from typing import Iterable
from .clients import Client
from .utils import copy_pdf, safe_name, is_pdf

def organize_exports(clients: Iterable[Client], output_dir: Path) -> list[Path]:
    """Copy only valid FcV/FcA PDFs; never create empty client/dossier folders."""
    written: list[Path] = []
    output_dir = Path(output_dir)
    for client in clients:
        client_files: list[Path] = []
        client_dir = output_dir / safe_name(client.name)
        for dossier in client.dossiers:
            eligible = [
                invoice for invoice in dossier.invoices
                if invoice.kind in ("FcV", "FcA") and is_pdf(Path(invoice.pdf_path))
            ]
            if not eligible:
                continue
            dossier_dir = client_dir / safe_name(dossier.reference)
            for invoice in eligible:
                source = Path(invoice.pdf_path)
                filename = f"{invoice.kind}_{safe_name(source.stem)}.pdf"
                target = copy_pdf(source, dossier_dir / filename)
                client_files.append(target)
        if client_files:
            written.extend(client_files)
    return written
