"""
Area di Drag & Drop per il caricamento dei file PDF.

Usa ``tkinterdnd2`` per il drag & drop nativo quando disponibile e offre
sempre un pulsante "Sfoglia" come alternativa. Nessun limite di numero/peso.
"""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk
from tkinter import filedialog

from ..config import CORNER_RADIUS, PAD

# Import opzionale: se tkinterdnd2 non è installato, il D&D viene disabilitato
# ma il pulsante "Sfoglia" continua a funzionare.
try:
    from tkinterdnd2 import DND_FILES  # type: ignore

    _DND_AVAILABLE = True
except ImportError:  # pragma: no cover
    DND_FILES = None  # type: ignore
    _DND_AVAILABLE = False


class DropZone(ctk.CTkFrame):
    """
    Pannello tratteggiato che accetta file trascinati o selezionati via dialog.

    Args:
        master:    Widget contenitore.
        on_files:  Callback invocato con la lista dei percorsi selezionati.
    """

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        on_files: Callable[[list[str]], None],
        **kwargs,
    ) -> None:
        super().__init__(master, corner_radius=CORNER_RADIUS, **kwargs)
        self._on_files = on_files

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Contenitore centrale per icona, testo e pulsante.
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.grid(row=0, column=0)

        icon = ctk.CTkLabel(
            inner,
            text="📄  ⬇",
            font=ctk.CTkFont(size=34, weight="bold"),
        )
        icon.pack(pady=(0, PAD // 2))

        hint = "Trascina qui i tuoi PDF" if _DND_AVAILABLE else "Aggiungi i tuoi PDF"
        title = ctk.CTkLabel(
            inner,
            text=hint,
            font=ctk.CTkFont(size=16, weight="bold"),
        )
        title.pack()

        subtitle = ctk.CTkLabel(
            inner,
            text="Nessun limite di numero o dimensione dei file",
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray60"),
        )
        subtitle.pack(pady=(2, PAD))

        browse_btn = ctk.CTkButton(
            inner,
            text="Sfoglia file…",
            width=160,
            corner_radius=CORNER_RADIUS,
            command=self._browse,
        )
        browse_btn.pack()

        # Registrazione del drag & drop, se disponibile.
        if _DND_AVAILABLE:
            self._register_dnd()

    # ----------------------------------------------------------------- #
    # Drag & Drop
    # ----------------------------------------------------------------- #
    def _register_dnd(self) -> None:
        """Registra il widget come destinazione di drop per i file."""
        try:
            self.drop_target_register(DND_FILES)  # type: ignore[attr-defined]
            self.dnd_bind("<<Drop>>", self._on_drop)  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 - alcuni temi/OS possono non supportarlo
            pass

    def _on_drop(self, event) -> None:  # noqa: ANN001 - evento Tk
        """Gestisce l'evento di drop estraendo i percorsi dei file."""
        paths = self._parse_drop_paths(event.data)
        if paths:
            self._on_files(paths)

    def _parse_drop_paths(self, data: str) -> list[str]:
        """
        Converte la stringa di drop di Tk in una lista di percorsi.

        Tk consegna i percorsi come **lista Tcl**: quelli contenenti spazi sono
        racchiusi tra parentesi graffe, es. ``{C:/Cartella con spazi/a.pdf} b.pdf``.
        La convenzione vale sia su Windows sia su macOS, dove i percorsi con
        spazi sono molto comuni (``/Users/nome/Il mio Drive/...``).

        Deleghiamo a ``tk.splitlist``, l'unico parser che conosce con esattezza
        le regole di quoting del Tcl; il parser manuale resta come rete di
        sicurezza se l'interprete non fosse disponibile.
        """
        try:
            tokens = [str(t) for t in self.tk.splitlist(data)]
        except Exception:  # noqa: BLE001 - fallback al parser manuale
            tokens = self._split_braced(data)

        return [t for t in tokens if t.lower().endswith(".pdf")]

    @staticmethod
    def _split_braced(data: str) -> list[str]:
        """Parser di riserva per le liste Tcl con percorsi tra graffe."""
        paths: list[str] = []
        token = ""
        in_braces = False

        for char in data:
            if char == "{":
                in_braces = True
                token = ""
            elif char == "}":
                in_braces = False
                paths.append(token)
                token = ""
            elif char == " " and not in_braces:
                if token:
                    paths.append(token)
                    token = ""
            else:
                token += char
        if token:
            paths.append(token)

        return paths

    # ----------------------------------------------------------------- #
    # Selezione via dialog
    # ----------------------------------------------------------------- #
    def _browse(self) -> None:
        """Apre il dialog di selezione file multipli."""
        paths = filedialog.askopenfilenames(
            title="Seleziona uno o più file PDF",
            filetypes=[("File PDF", "*.pdf"), ("Tutti i file", "*.*")],
        )
        if paths:
            self._on_files(list(paths))
