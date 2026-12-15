"""Invoice types and validation."""
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

InvoiceType = Literal["FcV", "FcA"]

@dataclass(frozen=True)
class Invoice:
    kind: InvoiceType
    pdf_path: Path

    def __post_init__(self) -> None:
        if self.kind not in ("FcV", "FcA"):
            raise ValueError("Only FcV and FcA invoices can be exported")
