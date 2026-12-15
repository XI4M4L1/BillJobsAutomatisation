"""Dossier model."""
from dataclasses import dataclass, field
from typing import List
from .invoices import Invoice

@dataclass
class Dossier:
    reference: str
    invoices: List[Invoice] = field(default_factory=list)
