"""
Worker di compressione in background.

Elabora la coda di file PDF in un thread separato per non bloccare la UI.
La comunicazione con il thread principale avviene tramite callback; spetta al
chiamante (la UI) marshalare gli aggiornamenti sul main thread (es. con
``after()`` di Tk).
"""

from __future__ import annotations

import os
import threading
from collections.abc import Callable

from ..config import COMPRESSED_SUFFIX, CompressionLevel, SaveMode
from .compressor import CompressionError, compress_pdf
from .models import FileStatus, PdfFile


# Tipi dei callback usati per notificare la UI.
ProgressCallback = Callable[[PdfFile], None]
"""Invocato quando lo stato di un singolo file cambia."""

BatchProgressCallback = Callable[[int, int], None]
"""Invocato con (completati, totali) per aggiornare la barra globale."""

DoneCallback = Callable[[], None]
"""Invocato al termine dell'intero batch."""


class CompressionWorker:
    """
    Gestisce l'esecuzione asincrona della compressione di un batch di file.

    Espone metodi per avviare e annullare l'elaborazione. L'annullamento è
    cooperativo: il file in corso viene completato, i successivi vengono saltati.
    """

    def __init__(
        self,
        *,
        on_file_update: ProgressCallback,
        on_batch_progress: BatchProgressCallback,
        on_done: DoneCallback,
    ) -> None:
        self._on_file_update = on_file_update
        self._on_batch_progress = on_batch_progress
        self._on_done = on_done

        self._thread: threading.Thread | None = None
        self._cancel_event = threading.Event()

    # ----------------------------------------------------------------- #
    # API pubblica
    # ----------------------------------------------------------------- #
    @property
    def is_running(self) -> bool:
        """True se è in corso un'elaborazione."""
        return self._thread is not None and self._thread.is_alive()

    def start(
        self,
        files: list[PdfFile],
        level: CompressionLevel,
        save_mode: SaveMode,
        output_folder: str | None,
    ) -> None:
        """
        Avvia l'elaborazione del batch in un thread dedicato.

        Args:
            files:         File da elaborare (solo quelli in coda verranno trattati).
            level:         Livello di compressione selezionato.
            save_mode:     Strategia di salvataggio.
            output_folder: Cartella di destinazione (se save_mode == OUTPUT_FOLDER).
        """
        if self.is_running:
            return

        self._cancel_event.clear()
        self._thread = threading.Thread(
            target=self._run,
            args=(files, level, save_mode, output_folder),
            daemon=True,
        )
        self._thread.start()

    def cancel(self) -> None:
        """Richiede l'annullamento cooperativo dell'elaborazione in corso."""
        self._cancel_event.set()

    # ----------------------------------------------------------------- #
    # Logica interna (eseguita nel thread di background)
    # ----------------------------------------------------------------- #
    def _run(
        self,
        files: list[PdfFile],
        level: CompressionLevel,
        save_mode: SaveMode,
        output_folder: str | None,
    ) -> None:
        # Consideriamo solo i file ancora in coda (o in errore da ritentare).
        pending = [f for f in files if f.status in (FileStatus.QUEUED, FileStatus.ERROR)]
        total = len(pending)
        completed = 0

        self._on_batch_progress(completed, total)

        for pdf in pending:
            if self._cancel_event.is_set():
                pdf.status = FileStatus.SKIPPED
                self._on_file_update(pdf)
                completed += 1
                self._on_batch_progress(completed, total)
                continue

            # Segnala l'inizio dell'elaborazione del file.
            pdf.reset()
            pdf.status = FileStatus.PROCESSING
            self._on_file_update(pdf)

            try:
                output_path = self._resolve_output_path(pdf, save_mode, output_folder)
                compressed_size = compress_pdf(pdf.path, output_path, level)

                pdf.compressed_size = compressed_size
                pdf.output_path = output_path
                pdf.status = FileStatus.DONE
            except CompressionError as exc:
                pdf.status = FileStatus.ERROR
                pdf.error_message = str(exc)
            except Exception as exc:  # noqa: BLE001 - rete di sicurezza anti-crash
                pdf.status = FileStatus.ERROR
                pdf.error_message = f"Errore imprevisto: {exc}"

            self._on_file_update(pdf)
            completed += 1
            self._on_batch_progress(completed, total)

        self._on_done()

    @staticmethod
    def _resolve_output_path(
        pdf: PdfFile,
        save_mode: SaveMode,
        output_folder: str | None,
    ) -> str:
        """
        Determina il percorso di output di un file in base alla modalità di salvataggio.
        """
        directory, filename = os.path.split(pdf.path)
        stem, ext = os.path.splitext(filename)

        if save_mode == SaveMode.OVERWRITE:
            return pdf.path

        if save_mode == SaveMode.OUTPUT_FOLDER and output_folder:
            return os.path.join(output_folder, filename)

        # SaveMode.SUFFIX (default): stessa cartella con suffisso "_compressed".
        return os.path.join(directory, f"{stem}{COMPRESSED_SUFFIX}{ext}")
