"""
Modelli dati dell'applicazione.

Definisce la rappresentazione di un singolo file PDF nella coda di lavoro,
incluso il suo stato di avanzamento e i risultati della compressione.
"""

from __future__ import annotations

import os
import uuid
from dataclasses import dataclass, field
from enum import Enum


class FileStatus(str, Enum):
    """Stati possibili di un file all'interno della coda di elaborazione."""

    QUEUED = "In coda"
    PROCESSING = "In elaborazione"
    DONE = "Completato"
    ERROR = "Errore"
    SKIPPED = "Saltato"


def human_readable_size(num_bytes: int | None) -> str:
    """
    Converte una dimensione in byte in una stringa leggibile (KB, MB, GB).

    Args:
        num_bytes: Dimensione in byte, oppure None se non disponibile.

    Returns:
        Stringa formattata, es. "1.4 MB". Restituisce "—" se non disponibile.
    """
    if num_bytes is None:
        return "—"
    if num_bytes < 0:
        return "—"

    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024.0 or unit == "TB":
            # Niente decimali per i byte, una cifra decimale per il resto.
            if unit == "B":
                return f"{int(size)} {unit}"
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} TB"


@dataclass
class PdfFile:
    """
    Rappresenta un file PDF caricato nella dashboard.

    Attributi:
        path:            Percorso assoluto del file di origine.
        original_size:   Dimensione originale in byte.
        status:          Stato corrente nella coda.
        compressed_size: Dimensione dopo la compressione (None finché non completato).
        output_path:     Percorso del file compresso prodotto.
        error_message:   Messaggio di errore specifico (se status == ERROR).
        id:              Identificatore univoco usato dalla UI per il binding.
    """

    path: str
    original_size: int = 0
    status: FileStatus = FileStatus.QUEUED
    compressed_size: int | None = None
    output_path: str | None = None
    error_message: str | None = None
    id: str = field(default_factory=lambda: uuid.uuid4().hex)

    def __post_init__(self) -> None:
        # Calcola la dimensione originale se non fornita esplicitamente.
        if not self.original_size and os.path.isfile(self.path):
            try:
                self.original_size = os.path.getsize(self.path)
            except OSError:
                self.original_size = 0

    # ----------------------------------------------------------------- #
    # Proprietà di comodo per la UI
    # ----------------------------------------------------------------- #
    @property
    def name(self) -> str:
        """Nome del file (senza percorso)."""
        return os.path.basename(self.path)

    @property
    def saving_ratio(self) -> float | None:
        """
        Percentuale di spazio risparmiato (0-100), o None se non calcolabile.
        Valori negativi (file diventato più grande) sono normalizzati a 0.
        """
        if not self.original_size or self.compressed_size is None:
            return None
        ratio = (1 - self.compressed_size / self.original_size) * 100
        return max(0.0, ratio)

    @property
    def saving_label(self) -> str:
        """Etichetta leggibile della percentuale di risparmio."""
        ratio = self.saving_ratio
        if ratio is None:
            return "—"
        return f"-{ratio:.0f}%"

    def reset(self) -> None:
        """Riporta il file allo stato iniziale (utile prima di una ri-elaborazione)."""
        self.status = FileStatus.QUEUED
        self.compressed_size = None
        self.output_path = None
        self.error_message = None
