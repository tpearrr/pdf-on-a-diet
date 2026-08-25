"""
Lista scorrevole dei file PDF caricati.

Mostra, per ogni file: nome, dimensione originale, stato, dimensione compressa
e percentuale di risparmio. Ogni riga ha un pulsante per la rimozione e, in
caso di errore, mostra il messaggio specifico (es. "PDF protetto da password").
"""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from ..config import CORNER_RADIUS
from ..core.models import FileStatus, PdfFile, human_readable_size


# Colori associati a ciascuno stato (light, dark).
_STATUS_COLORS: dict[FileStatus, tuple[str, str]] = {
    FileStatus.QUEUED: ("gray45", "gray60"),
    FileStatus.PROCESSING: ("#0a84ff", "#409cff"),
    FileStatus.DONE: ("#1a9c54", "#2ecc71"),
    FileStatus.ERROR: ("#d0342c", "#ff6b61"),
    FileStatus.SKIPPED: ("gray45", "gray60"),
}

# Larghezze proporzionali delle colonne (weight della griglia).
_COLUMNS = [
    ("File", 5),
    ("Originale", 2),
    ("Stato", 2),
    ("Compresso", 2),
    ("Risparmio", 2),
    ("", 1),  # Colonna del pulsante rimuovi.
]


class _Header(ctk.CTkFrame):
    """Intestazione fissa con i titoli delle colonne."""

    def __init__(self, master: ctk.CTkBaseClass, **kwargs) -> None:
        super().__init__(master, corner_radius=CORNER_RADIUS, **kwargs)
        for col, (title, weight) in enumerate(_COLUMNS):
            self.grid_columnconfigure(col, weight=weight)
            if title:
                ctk.CTkLabel(
                    self,
                    text=title,
                    font=ctk.CTkFont(size=12, weight="bold"),
                    anchor="w",
                ).grid(row=0, column=col, padx=10, pady=6, sticky="w")


class FileRow(ctk.CTkFrame):
    """
    Riga della lista che rappresenta un singolo :class:`PdfFile`.

    Si auto-aggiorna chiamando :meth:`refresh` quando lo stato del modello cambia.
    """

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        pdf: PdfFile,
        on_remove: Callable[[PdfFile], None],
        **kwargs,
    ) -> None:
        super().__init__(master, corner_radius=CORNER_RADIUS, **kwargs)
        self.pdf = pdf
        self._on_remove = on_remove

        for col, (_, weight) in enumerate(_COLUMNS):
            self.grid_columnconfigure(col, weight=weight)

        # Colonna 0: nome file + eventuale messaggio d'errore.
        self._name_label = ctk.CTkLabel(
            self,
            text=pdf.name,
            anchor="w",
            font=ctk.CTkFont(size=13),
        )
        self._name_label.grid(row=0, column=0, padx=10, pady=(6, 0), sticky="w")

        self._error_label = ctk.CTkLabel(
            self,
            text="",
            anchor="w",
            font=ctk.CTkFont(size=11),
            text_color=_STATUS_COLORS[FileStatus.ERROR],
        )
        self._error_label.grid(row=1, column=0, padx=10, pady=(0, 6), sticky="w")

        # Colonna 1: dimensione originale.
        self._original_label = ctk.CTkLabel(
            self, text=human_readable_size(pdf.original_size), anchor="w"
        )
        self._original_label.grid(row=0, column=1, rowspan=2, padx=10, sticky="w")

        # Colonna 2: stato.
        self._status_label = ctk.CTkLabel(self, text=pdf.status.value, anchor="w")
        self._status_label.grid(row=0, column=2, rowspan=2, padx=10, sticky="w")

        # Colonna 3: dimensione compressa.
        self._compressed_label = ctk.CTkLabel(self, text="—", anchor="w")
        self._compressed_label.grid(row=0, column=3, rowspan=2, padx=10, sticky="w")

        # Colonna 4: risparmio percentuale.
        self._saving_label = ctk.CTkLabel(
            self, text="—", anchor="w", font=ctk.CTkFont(weight="bold")
        )
        self._saving_label.grid(row=0, column=4, rowspan=2, padx=10, sticky="w")

        # Colonna 5: pulsante rimuovi.
        self._remove_btn = ctk.CTkButton(
            self,
            text="✕",
            width=28,
            height=28,
            corner_radius=CORNER_RADIUS,
            fg_color="transparent",
            hover_color=("gray80", "gray30"),
            text_color=("gray30", "gray70"),
            command=lambda: self._on_remove(self.pdf),
        )
        self._remove_btn.grid(row=0, column=5, rowspan=2, padx=6, sticky="e")

        self.refresh()

    def refresh(self) -> None:
        """Aggiorna i widget della riga in base allo stato corrente del modello."""
        pdf = self.pdf

        self._status_label.configure(
            text=pdf.status.value,
            text_color=_STATUS_COLORS.get(pdf.status, ("gray45", "gray60")),
        )

        self._compressed_label.configure(
            text=human_readable_size(pdf.compressed_size)
            if pdf.compressed_size is not None
            else "—"
        )
        self._saving_label.configure(text=pdf.saving_label)

        # Mostra/nasconde il messaggio d'errore.
        if pdf.status == FileStatus.ERROR and pdf.error_message:
            self._error_label.configure(text=f"⚠ {pdf.error_message}")
        else:
            self._error_label.configure(text="")

        # Disabilita la rimozione durante l'elaborazione del file.
        self._remove_btn.configure(
            state="disabled" if pdf.status == FileStatus.PROCESSING else "normal"
        )


class FileListView(ctk.CTkFrame):
    """
    Contenitore con intestazione e area scorrevole delle righe file.

    Gestisce internamente la mappa id-file -> riga per aggiornamenti efficienti.
    """

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        on_remove: Callable[[PdfFile], None],
        **kwargs,
    ) -> None:
        super().__init__(master, fg_color="transparent", **kwargs)
        self._on_remove = on_remove
        self._rows: dict[str, FileRow] = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        _Header(self).grid(row=0, column=0, sticky="ew", pady=(0, 6))

        self._scroll = ctk.CTkScrollableFrame(self, corner_radius=CORNER_RADIUS)
        self._scroll.grid(row=1, column=0, sticky="nsew")
        self._scroll.grid_columnconfigure(0, weight=1)

        # Etichetta mostrata quando la lista è vuota.
        self._empty_label = ctk.CTkLabel(
            self._scroll,
            text="Nessun file in coda.",
            text_color=("gray50", "gray55"),
        )
        self._empty_label.grid(row=0, column=0, pady=20)

    # ----------------------------------------------------------------- #
    # API pubblica
    # ----------------------------------------------------------------- #
    def add_file(self, pdf: PdfFile) -> None:
        """Aggiunge una riga per il file indicato (se non già presente)."""
        if pdf.id in self._rows:
            return
        self._empty_label.grid_remove()

        row = FileRow(self._scroll, pdf, self._on_remove)
        row.grid(row=len(self._rows), column=0, sticky="ew", pady=3, padx=2)
        self._rows[pdf.id] = row

    def remove_file(self, pdf: PdfFile) -> None:
        """Rimuove la riga associata al file e ricompatta la griglia."""
        row = self._rows.pop(pdf.id, None)
        if row is not None:
            row.destroy()
            self._relayout()
        if not self._rows:
            self._empty_label.grid()

    def update_file(self, pdf: PdfFile) -> None:
        """Forza l'aggiornamento visivo della riga del file (thread-safe via UI)."""
        row = self._rows.get(pdf.id)
        if row is not None:
            row.refresh()

    def clear(self) -> None:
        """Rimuove tutte le righe."""
        for row in self._rows.values():
            row.destroy()
        self._rows.clear()
        self._empty_label.grid()

    @property
    def count(self) -> int:
        """Numero di file attualmente in lista."""
        return len(self._rows)

    # ----------------------------------------------------------------- #
    # Interno
    # ----------------------------------------------------------------- #
    def _relayout(self) -> None:
        """Riassegna gli indici di riga dopo una rimozione."""
        for index, row in enumerate(self._rows.values()):
            row.grid_configure(row=index)
