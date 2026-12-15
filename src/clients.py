"""Client model."""
from dataclasses import dataclass, field
from typing import List
from .dossiers import Dossier

@dataclass
class Client:
    name: str
    dossiers: List[Dossier] = field(default_factory=list)
