"""
Motore di compressione PDF.

Usa Ghostscript come backend primario (compressione di alta qualità con
downsampling immagini). Se Ghostscript non è disponibile, ricade su un
fallback basato su ``pypdf`` che applica la compressione lossless dei flussi.

Tutte le operazioni sono progettate per non sollevare eccezioni non gestite:
gli errori (PDF protetto, corrotto, ecc.) sono incapsulati in
``CompressionError`` con un messaggio leggibile.
"""

from __future__ import annotations

import os
import subprocess
import tempfile

from ..config import COMPRESSION_PROFILES, CompressionLevel, CompressionProfile
from . import ghostscript
from .platform_info import subprocess_kwargs


class CompressionError(Exception):
    """Errore controllato durante la compressione di un singolo file."""


def _validate_pdf(path: str) -> None:
    """
    Verifica preliminarmente che il file esista, sia leggibile e non sia
    protetto da password. Solleva ``CompressionError`` con messaggio specifico.
    """
    if not os.path.isfile(path):
        raise CompressionError("File non trovato.")

    if os.path.getsize(path) == 0:
        raise CompressionError("Il file è vuoto.")

    # Validazione e rilevamento password tramite pypdf.
    try:
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError
    except ImportError:  # pragma: no cover - dipendenza garantita da requirements
        return  # Se pypdf non c'è, lasciamo che sia Ghostscript a gestire.

    try:
        reader = PdfReader(path)
        if reader.is_encrypted:
            # Proviamo a sbloccare con password vuota (PDF "cifrati" ma senza pwd).
            try:
                if reader.decrypt("") == 0:  # 0 = password errata/necessaria
                    raise CompressionError("PDF protetto da password.")
            except NotImplementedError as exc:
                raise CompressionError(
                    "PDF con cifratura non supportata."
                ) from exc
        # Accesso alle pagine per intercettare file corrotti.
        _ = len(reader.pages)
    except CompressionError:
        raise
    except PdfReadError as exc:
        raise CompressionError("PDF corrotto o illeggibile.") from exc
    except Exception as exc:  # noqa: BLE001 - vogliamo un messaggio uniforme
        raise CompressionError(f"Impossibile leggere il PDF: {exc}") from exc


def _compress_with_ghostscript(
    input_path: str,
    output_path: str,
    profile: CompressionProfile,
) -> None:
    """
    Comprime un PDF tramite Ghostscript secondo il profilo indicato.

    Solleva ``CompressionError`` se Ghostscript fallisce.
    """
    gs = ghostscript.find_ghostscript()
    if not gs:
        raise CompressionError("Ghostscript non disponibile.")

    # Argomenti Ghostscript:
    # -dPDFSETTINGS imposta il preset di base; i parametri di downsampling
    # successivi lo affinano in base al profilo scelto.
    args = [
        gs,
        "-sDEVICE=pdfwrite",
        "-dCompatibilityLevel=1.7",
        f"-dPDFSETTINGS={profile.pdf_settings}",
        "-dNOPAUSE",
        "-dQUIET",
        "-dBATCH",
        "-dSAFER",
        # Downsampling immagini a colori.
        "-dDownsampleColorImages=true",
        "-dColorImageDownsampleType=/Bicubic",
        f"-dColorImageResolution={profile.image_dpi}",
        # Downsampling immagini in scala di grigi.
        "-dDownsampleGrayImages=true",
        "-dGrayImageDownsampleType=/Bicubic",
        f"-dGrayImageResolution={profile.image_dpi}",
        # Downsampling immagini monocromatiche.
        "-dDownsampleMonoImages=true",
        "-dMonoImageDownsampleType=/Subsample",
        f"-dMonoImageResolution={profile.mono_dpi}",
        # Ottimizzazioni generali.
        "-dDetectDuplicateImages=true",
        "-dCompressFonts=true",
        "-dSubsetFonts=true",
        f"-sOutputFile={output_path}",
        input_path,
    ]

    try:
        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=60 * 30,  # 30 minuti di sicurezza per file molto grandi.
            **subprocess_kwargs(),
        )
    except subprocess.TimeoutExpired as exc:
        raise CompressionError("Timeout: il file è troppo grande o complesso.") from exc
    except OSError as exc:
        raise CompressionError(f"Errore di sistema con Ghostscript: {exc}") from exc

    if result.returncode != 0 or not os.path.isfile(output_path):
        detail = (result.stderr or result.stdout or "").strip()
        detail = detail.splitlines()[-1] if detail else "errore sconosciuto"
        raise CompressionError(f"Ghostscript ha fallito: {detail}")


def _compress_with_pypdf(input_path: str, output_path: str) -> None:
    """
    Fallback lossless basato su pypdf: ricomprime i flussi di contenuto e
    rimuove i metadati superflui. Riduzione minore rispetto a Ghostscript.
    """
    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError as exc:  # pragma: no cover
        raise CompressionError(
            "Né Ghostscript né pypdf sono disponibili."
        ) from exc

    try:
        reader = PdfReader(input_path)
        writer = PdfWriter()

        for page in reader.pages:
            writer.add_page(page)

        # Compressione lossless dei flussi (le pagine devono già essere nel writer).
        for page in writer.pages:
            page.compress_content_streams()

        # Rimuove i metadati per un piccolo guadagno aggiuntivo.
        writer.add_metadata({})

        with open(output_path, "wb") as fh:
            writer.write(fh)
    except Exception as exc:  # noqa: BLE001
        raise CompressionError(f"Compressione fallback fallita: {exc}") from exc


def compress_pdf(
    input_path: str,
    output_path: str,
    level: CompressionLevel,
) -> int:
    """
    Comprime un singolo PDF e ne scrive il risultato su ``output_path``.

    Il file viene prima scritto in un file temporaneo e spostato solo a
    operazione riuscita, così da supportare in sicurezza la sovrascrittura
    del file originale.

    Args:
        input_path:  Percorso del PDF di origine.
        output_path: Percorso di destinazione del PDF compresso.
        level:       Livello di compressione richiesto.

    Returns:
        Dimensione in byte del file compresso.

    Raises:
        CompressionError: in caso di file protetto, corrotto o errore del motore.
    """
    profile = COMPRESSION_PROFILES[level]

    # Validazione preliminare (intercetta password/corruzione con messaggi chiari).
    _validate_pdf(input_path)

    # Scriviamo su un file temporaneo nella stessa cartella di destinazione,
    # per garantire un rename atomico e supportare l'overwrite sicuro.
    out_dir = os.path.dirname(os.path.abspath(output_path)) or "."
    os.makedirs(out_dir, exist_ok=True)

    fd, tmp_path = tempfile.mkstemp(suffix=".pdf", dir=out_dir)
    os.close(fd)

    try:
        if ghostscript.is_ghostscript_available():
            _compress_with_ghostscript(input_path, tmp_path, profile)
        else:
            _compress_with_pypdf(input_path, tmp_path)

        compressed_size = os.path.getsize(tmp_path)
        original_size = os.path.getsize(input_path)

        # Se la "compressione" ha prodotto un file più grande, conserviamo
        # l'originale copiandolo (può capitare con PDF già ottimizzati).
        if compressed_size >= original_size:
            import shutil

            shutil.copyfile(input_path, tmp_path)
            compressed_size = os.path.getsize(tmp_path)

        # Sostituzione atomica del file di destinazione.
        os.replace(tmp_path, output_path)
        return compressed_size
    except Exception:
        # Pulizia del temporaneo in caso di errore.
        if os.path.isfile(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        raise
