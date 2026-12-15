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
            dossiers.append(Dossier(reference=str(raw_dossier["reference"]), invoices=invoices))
        clients.append(Client(name=str(raw_client["name"]), dossiers=dossiers))
    return clients

def main() -> None:
    parser = argparse.ArgumentParser(description="BillJobs PDF export organizer")
    sub = parser.add_subparsers(dest="command", required=True)
    organize = sub.add_parser("organize", help="Organize PDFs listed in a JSON manifest")
    organize.add_argument("manifest", type=Path)
    organize.add_argument("--output", type=Path, default=Path("Export"))
    inspect = sub.add_parser("inspect-ui", help="Inspect BillJobs Windows controls")
    inspect.add_argument("--window-title", required=True)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if args.command == "organize":
        files = organize_exports(load_manifest(args.manifest), args.output)
        print(f"{len(files)} PDF(s) classé(s) dans {args.output.resolve()}")
    elif args.command == "inspect-ui":
        inspect_billjobs_window(args.window_title)

if __name__ == "__main__":
    main()
