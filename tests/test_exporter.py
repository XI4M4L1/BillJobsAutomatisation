from pathlib import Path
from src.clients import Client
from src.dossiers import Dossier
from src.invoices import Invoice
from src.exporter import organize_exports

def make_pdf(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"%PDF-1.4\\n% test pdf content")
    return path

def test_exports_only_fcv_and_fca_and_skips_empty_folders(tmp_path):
    source_v = make_pdf(tmp_path / "source" / "sale.pdf")
    source_a = make_pdf(tmp_path / "source" / "purchase.pdf")
    clients = [
        Client("Client A", [
            Dossier("14807", [Invoice("FcV", source_v), Invoice("FcA", source_a)]),
            Dossier("14808", []),
        ]),
        Client("Client B", [Dossier("20000", [])]),
    ]
    result = organize_exports(clients, tmp_path / "Export")
    assert len(result) == 2
    assert (tmp_path / "Export" / "Client A" / "14807").is_dir()
    assert not (tmp_path / "Export" / "Client A" / "14808").exists()
    assert not (tmp_path / "Export" / "Client B").exists()
    assert {p.name.split("_")[0] for p in result} == {"FcV", "FcA"}

def test_invalid_pdf_is_ignored_and_dossier_not_created(tmp_path):
    invalid = tmp_path / "not-a-pdf.pdf"
    invalid.write_text("not a pdf")
    clients = [Client("Client", [Dossier("123", [Invoice("FcV", invalid)])])]
    result = organize_exports(clients, tmp_path / "Export")
    assert result == []
    assert not (tmp_path / "Export" / "Client").exists()

def test_duplicate_names_do_not_overwrite(tmp_path):
    first = make_pdf(tmp_path / "a" / "same.pdf")
    second = make_pdf(tmp_path / "b" / "same.pdf")
    clients = [Client("Client", [Dossier("1", [
        Invoice("FcV", first), Invoice("FcV", second)
    ])])]
    result = organize_exports(clients, tmp_path / "Export")
    assert len(result) == 2
    assert len({p.name for p in result}) == 2
