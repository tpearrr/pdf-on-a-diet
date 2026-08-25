"""
Finestra principale dell'applicazione "PDF on a Diet".

Assembla i componenti UI (drop zone, lista file, pannello impostazioni) e li
collega al worker di compressione asincrono. Gli aggiornamenti provenienti dal
thread di background vengono marshalati sul main thread tramite ``after()``.
"""

from __future__ import annotations

import os
from tkinter import messagebox

import customtkinter as ctk

# Abilitazione del Drag & Drop: tkinterdnd2 fornisce una root specializzata.
try:
    from tkinterdnd2 import TkinterDnD  # type: ignore

    _DND_AVAILABLE = True
except ImportError:  # pragma: no cover
    TkinterDnD = None  # type: ignore
    _DND_AVAILABLE = False

from .config import (
    APP_BUNDLE_ID,
    APP_NAME,
    APP_VERSION,
    PAD,
    WINDOW_DEFAULT_HEIGHT,
    WINDOW_DEFAULT_WIDTH,
    WINDOW_MIN_HEIGHT,
    WINDOW_MIN_WIDTH,
    AppSettings,
    SaveMode,
)
from .core.models import FileStatus, PdfFile
from .core.platform_info import IS_MACOS, IS_WINDOWS, resource_path
from .core.worker import CompressionWorker
from .ui.drop_zone import DropZone
from .ui.file_list import FileListView
from .ui.settings_panel import SettingsPanel


# customtkinter non eredita automaticamente dalla root di TkinterDnD; creiamo
# una classe ibrida che combina la finestra di customtkinter con il supporto D&D.
if _DND_AVAILABLE:

    class _Root(ctk.CTk, TkinterDnD.DnDWrapper):  # type: ignore[misc]
        """Root di customtkinter con supporto Drag & Drop di tkinterdnd2."""

        def __init__(self, *args, **kwargs) -> None:
            super().__init__(*args, **kwargs)
            self.TkdndVersion = TkinterDnD._require(self)  # type: ignore[attr-defined]

else:

    class _Root(ctk.CTk):  # type: ignore[no-redef]
        """Root di customtkinter (senza Drag & Drop)."""


class PdfDietApp(_Root):
    """Applicazione principale: finestra, layout e orchestrazione del lavoro."""

    def __init__(self, initial_files: list[str] | None = None) -> None:
        super().__init__()

        # Stato applicativo.
        self._settings = AppSettings()
        self._files: list[PdfFile] = []
        self._worker = CompressionWorker(
            on_file_update=self._on_file_update,
            on_batch_progress=self._on_batch_progress,
            on_done=self._on_batch_done,
        )

        # Configurazione tema globale.
        ctk.set_appearance_mode(self._settings.appearance)
        ctk.set_default_color_theme("blue")

        self._configure_window()
        self._build_layout()
        self._set_icon()

        if IS_MACOS:
            self._apply_macos_tweaks()

        # File passati dall'esterno: riga di comando, "Apri con..." di Windows,
        # o drop sull'icona del Dock su macOS (abilitato da argv_emulation).
        if initial_files:
            self._add_files(initial_files)

    # ----------------------------------------------------------------- #
    # Setup finestra e layout
    # ----------------------------------------------------------------- #
    def _configure_window(self) -> None:
        self.title(f"{APP_NAME}  ·  v{APP_VERSION}")
        self.geometry(f"{WINDOW_DEFAULT_WIDTH}x{WINDOW_DEFAULT_HEIGHT}")
        self.minsize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)

        # Layout principale a due colonne: contenuto (sx) e impostazioni (dx).
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0, minsize=280)
        self.grid_rowconfigure(0, weight=1)

    def _set_icon(self) -> None:
        """
        Imposta l'icona della finestra, in modo specifico per piattaforma.

        - **Windows**: ``iconbitmap`` con il file ``.ico`` + AppUserModelID, per
          mostrare l'icona corretta nella taskbar invece del logo di Python.
        - **macOS / Linux**: ``iconphoto`` con il PNG. Su macOS l'icona del Dock
          proviene dal bundle ``.app`` (file ``.icns``), non da Tk: quando l'app
          gira da sorgente il Dock mostrerà comunque l'icona di Python.
        """
        if IS_WINDOWS:
            self._set_icon_windows()
        else:
            self._set_icon_unix()

    def _set_icon_windows(self) -> None:
        """Icona finestra + identità taskbar su Windows."""
        icon_path = resource_path("assets", "icon.ico")
        if not os.path.exists(icon_path):
            return
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                f"{APP_BUNDLE_ID}.{APP_VERSION}"
            )
            self.iconbitmap(icon_path)
        except Exception:  # noqa: BLE001 - l'icona non è mai un errore bloccante
            pass

    def _set_icon_unix(self) -> None:
        """Icona finestra su macOS e Linux, a partire dal PNG del logo."""
        icon_path = resource_path("assets", "icon.png")
        if not os.path.exists(icon_path):
            return
        try:
            import tkinter as tk

            # Tk 8.6 legge il PNG nativamente: nessuna dipendenza aggiuntiva.
            # Il riferimento va conservato, altrimenti il GC scarta l'immagine.
            self._icon_image = tk.PhotoImage(file=icon_path)
            self.iconphoto(True, self._icon_image)
        except Exception:  # noqa: BLE001
            pass

    def _apply_macos_tweaks(self) -> None:
        """
        Rifiniture specifiche di macOS.

        Su macOS una finestra Tk viene spesso aperta *dietro* il terminale o
        l'applicazione precedente: la portiamo esplicitamente in primo piano e
        le diamo il fuoco, senza però lasciarla "always on top".
        """
        try:
            self.lift()
            self.attributes("-topmost", True)
            # Rimuove il topmost al primo ciclo di eventi: la finestra resta
            # davanti all'avvio ma non ruba il fuoco per sempre.
            self.after(300, lambda: self.attributes("-topmost", False))
            self.focus_force()
        except Exception:  # noqa: BLE001 - rifinitura puramente estetica
            pass

    def _build_layout(self) -> None:
        # --- Colonna sinistra: contenuto principale --- #
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=0, column=0, padx=(PAD, PAD // 2), pady=PAD, sticky="nsew")
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(1, weight=1)

        # Header con titolo applicazione.
        header = ctk.CTkFrame(content, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, PAD))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            header,
            text="PDF on a Diet",
            font=ctk.CTkFont(size=24, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text="Comprimi i tuoi PDF senza limiti, in locale.",
            font=ctk.CTkFont(size=13),
            text_color=("gray40", "gray60"),
            anchor="w",
        ).grid(row=1, column=0, sticky="w")

        # Area centrale impilata: drop zone + lista file.
        center = ctk.CTkFrame(content, fg_color="transparent")
        center.grid(row=1, column=0, sticky="nsew")
        center.grid_columnconfigure(0, weight=1)
        center.grid_rowconfigure(1, weight=1)

        self._drop_zone = DropZone(center, on_files=self._add_files, height=150)
        self._drop_zone.grid(row=0, column=0, sticky="ew", pady=(0, PAD))

        self._file_list = FileListView(center, on_remove=self._remove_file)
        self._file_list.grid(row=1, column=0, sticky="nsew")

        # Barra inferiore: progresso + azioni.
        self._build_action_bar(content)

        # --- Colonna destra: impostazioni --- #
        self._settings_panel = SettingsPanel(
            self,
            self._settings,
            on_appearance=self._set_appearance,
        )
        self._settings_panel.grid(
            row=0, column=1, padx=(PAD // 2, PAD), pady=PAD, sticky="nsew"
        )

    def _build_action_bar(self, parent: ctk.CTkBaseClass) -> None:
        bar = ctk.CTkFrame(parent, fg_color="transparent")
        bar.grid(row=2, column=0, sticky="ew", pady=(PAD, 0))
        bar.grid_columnconfigure(1, weight=1)

        # Pulsante svuota lista.
        self._clear_btn = ctk.CTkButton(
            bar,
            text="Svuota",
            width=90,
            fg_color="transparent",
            border_width=1,
            text_color=("gray20", "gray80"),
            command=self._clear_files,
        )
        self._clear_btn.grid(row=0, column=0, padx=(0, PAD))

        # Barra di avanzamento globale + etichetta.
        progress_frame = ctk.CTkFrame(bar, fg_color="transparent")
        progress_frame.grid(row=0, column=1, sticky="ew", padx=PAD)
        progress_frame.grid_columnconfigure(0, weight=1)

        self._progress = ctk.CTkProgressBar(progress_frame)
        self._progress.set(0)
        self._progress.grid(row=0, column=0, sticky="ew")

        self._progress_label = ctk.CTkLabel(
            progress_frame,
            text="Pronto",
            font=ctk.CTkFont(size=11),
            text_color=("gray40", "gray60"),
        )
        self._progress_label.grid(row=1, column=0, sticky="w", pady=(2, 0))

        # Pulsante principale "Comprimi PDF".
        self._compress_btn = ctk.CTkButton(
            bar,
            text="Comprimi PDF",
            width=160,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._start_compression,
        )
        self._compress_btn.grid(row=0, column=2, padx=(PAD, 0))

    # ----------------------------------------------------------------- #
    # Gestione file
    # ----------------------------------------------------------------- #
    def _add_files(self, paths: list[str]) -> None:
        """Aggiunge file alla coda, evitando duplicati e file non validi."""
        existing = {f.path for f in self._files}
        added = 0
        for path in paths:
            normalized = os.path.abspath(path)
            if not normalized.lower().endswith(".pdf"):
                continue
            if not os.path.isfile(normalized):
                continue
            if normalized in existing:
                continue

            pdf = PdfFile(path=normalized)
            self._files.append(pdf)
            self._file_list.add_file(pdf)
            existing.add(normalized)
            added += 1

        if added:
            self._update_progress_label()

    def _remove_file(self, pdf: PdfFile) -> None:
        """Rimuove un file dalla coda (se non in elaborazione)."""
        if pdf.status == FileStatus.PROCESSING:
            return
        self._files = [f for f in self._files if f.id != pdf.id]
        self._file_list.remove_file(pdf)
        self._update_progress_label()

    def _clear_files(self) -> None:
        """Svuota l'intera coda (bloccato durante l'elaborazione)."""
        if self._worker.is_running:
            return
        self._files.clear()
        self._file_list.clear()
        self._progress.set(0)
        self._update_progress_label()

    # ----------------------------------------------------------------- #
    # Compressione
    # ----------------------------------------------------------------- #
    def _start_compression(self) -> None:
        """Valida le condizioni e avvia il batch di compressione in background."""
        if self._worker.is_running:
            return

        if not self._files:
            messagebox.showinfo(APP_NAME, "Aggiungi almeno un file PDF da comprimere.")
            return

        # Validazione della cartella di destinazione, se richiesta.
        if self._settings.save_mode == SaveMode.OUTPUT_FOLDER:
            folder = self._settings.output_folder
            if not folder or not os.path.isdir(folder):
                messagebox.showwarning(
                    APP_NAME,
                    "Seleziona una cartella di destinazione valida nelle impostazioni.",
                )
                return

        # Avviso esplicito prima di sovrascrivere i file originali.
        if self._settings.save_mode == SaveMode.OVERWRITE:
            confirm = messagebox.askyesno(
                APP_NAME,
                "I file originali verranno SOVRASCRITTI con le versioni compresse.\n"
                "L'operazione non è reversibile.\n\nVuoi continuare?",
                icon="warning",
            )
            if not confirm:
                return

        # Reset dello stato dei file e della UI prima di partire.
        for pdf in self._files:
            pdf.reset()
            self._file_list.update_file(pdf)

        self._set_busy(True)
        self._progress.set(0)
        self._progress_label.configure(text="Avvio elaborazione…")

        self._worker.start(
            files=self._files,
            level=self._settings.level,
            save_mode=self._settings.save_mode,
            output_folder=self._settings.output_folder,
        )

    # ----------------------------------------------------------------- #
    # Callback del worker (eseguiti nel thread di background)
    # Vengono inoltrati al main thread tramite self.after(...).
    # ----------------------------------------------------------------- #
    def _on_file_update(self, pdf: PdfFile) -> None:
        self.after(0, self._file_list.update_file, pdf)

    def _on_batch_progress(self, completed: int, total: int) -> None:
        self.after(0, self._apply_batch_progress, completed, total)

    def _on_batch_done(self) -> None:
        self.after(0, self._finish_batch)

    # ----------------------------------------------------------------- #
    # Aggiornamenti UI (main thread)
    # ----------------------------------------------------------------- #
    def _apply_batch_progress(self, completed: int, total: int) -> None:
        fraction = (completed / total) if total else 0
        self._progress.set(fraction)
        self._progress_label.configure(
            text=f"Elaborazione… {completed}/{total} file"
        )

    def _finish_batch(self) -> None:
        self._set_busy(False)
        self._progress.set(1)

        done = sum(1 for f in self._files if f.status == FileStatus.DONE)
        errors = sum(1 for f in self._files if f.status == FileStatus.ERROR)

        # Calcolo del risparmio totale aggregato.
        total_original = sum(
            f.original_size for f in self._files if f.status == FileStatus.DONE
        )
        total_compressed = sum(
            (f.compressed_size or 0)
            for f in self._files
            if f.status == FileStatus.DONE
        )
        saved_pct = (
            (1 - total_compressed / total_original) * 100 if total_original else 0
        )

        summary = f"Completati: {done}"
        if errors:
            summary += f"  ·  Errori: {errors}"
        if done:
            summary += f"  ·  Risparmio totale: {saved_pct:.0f}%"
        self._progress_label.configure(text=summary)

    def _set_busy(self, busy: bool) -> None:
        """Abilita/disabilita i controlli durante l'elaborazione."""
        state = "disabled" if busy else "normal"
        self._compress_btn.configure(
            state=state,
            text="Elaborazione…" if busy else "Comprimi PDF",
        )
        self._clear_btn.configure(state=state)

    def _update_progress_label(self) -> None:
        count = self._file_list.count
        if count == 0:
            self._progress.set(0)
            self._progress_label.configure(text="Pronto")
        else:
            self._progress_label.configure(
                text=f"{count} file in coda"
            )

    # ----------------------------------------------------------------- #
    # Tema
    # ----------------------------------------------------------------- #
    def _set_appearance(self, mode: str) -> None:
        ctk.set_appearance_mode(mode)


def run(initial_files: list[str] | None = None) -> None:
    """
    Punto d'ingresso: crea e avvia l'applicazione.

    Args:
        initial_files: PDF da precaricare nella coda (argomenti da riga di
            comando, "Apri con..." su Windows, drop sull'icona su macOS).
    """
    app = PdfDietApp(initial_files=initial_files)
    app.mainloop()
