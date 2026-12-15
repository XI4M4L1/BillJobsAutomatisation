"""CLI for the PDF organizer and BillJobs UI inspection."""
from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from .clients import Client
from .dossiers import Dossier
from .invoices import Invoice
from .exporter import organize_exports
from .automation import inspect_billjobs_window
from .ui_inspection import inspect_controls
from .vision import detect_invoice_rows


def load_manifest(path: Path) -> list[Client]:
    data = json.loads(path.read_text(encoding="utf-8"))
    clients = []
    for raw_client in data.get("clients", []):
        dossiers = []
        for raw_dossier in raw_client.get("dossiers", []):
            invoices = [
                Invoice(kind=item["type"], pdf_path=Path(item["pdf"]))
                for item in raw_dossier.get("invoices", [])
                if item.get("type") in ("FcV", "FcA")
            ]
            dossiers.append(
                Dossier(reference=str(raw_dossier["reference"]), invoices=invoices)
            )
        clients.append(Client(name=str(raw_client["name"]), dossiers=dossiers))
    return clients


def main() -> None:
    parser = argparse.ArgumentParser(description="BillJobs PDF export organizer")
    sub = parser.add_subparsers(dest="command", required=True)

    organize = sub.add_parser("organize", help="Organize PDFs listed in a JSON manifest")
    organize.add_argument("manifest", type=Path)
    organize.add_argument("--output", type=Path, default=Path("Export"))

    inspect = sub.add_parser("inspect-ui", help="Inspect BillJobs Windows windows")
    inspect.add_argument("--window-title", required=True)

    detect = sub.add_parser(
        "detect-invoices",
        help="Detect visible FcA/FcV invoice rows with OCR (no clicks)",
    )
    detect.add_argument("--debug", action="store_true", help="Display raw OCR words and coordinates")

    controls = sub.add_parser(
        "inspect-controls",
        help="Read the BillJobs Windows UI Automation tree without clicking",
    )
    controls.add_argument("--window-title", required=True)
    controls.add_argument(
        "--output", type=Path, default=Path("diagnostics/billjobs_controls.txt")
    )

    args = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )

    if args.command == "organize":
        files = organize_exports(load_manifest(args.manifest), args.output)
        print(f"{len(files)} PDF(s) classé(s) dans {args.output.resolve()}")
    elif args.command == "inspect-ui":
        inspect_billjobs_window(args.window_title)
    elif args.command == "detect-invoices":
        rows = detect_invoice_rows(debug=args.debug)
        if not rows:
            print("Aucune ligne FcA/FcV détectée. Aucun clic effectué.")
        else:
            for row in rows:
                print(f"{row.kind} {row.number} | position OCR=({row.center_x}, {row.center_y})")
            print(f"{len(rows)} ligne(s) candidate(s). Aucun clic effectué.")
    elif args.command == "inspect-controls":
        report = inspect_controls(args.window_title, args.output)
        print(f"Inspection terminée : {report.resolve()}")
        print("Aucun clic, aucune saisie et aucun export n'ont été effectués.")


if __name__ == "__main__":
    main()
