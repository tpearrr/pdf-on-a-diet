"""
Configurazione globale dell'applicazione "PDF on a Diet".

Contiene:
- Metadati dell'applicazione.
- Definizione dei livelli di compressione (mappati sui preset Ghostscript).
- Costanti per la UI.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


# --------------------------------------------------------------------------- #
# Metadati applicazione
# --------------------------------------------------------------------------- #
APP_NAME: str = "PDF on a Diet"
APP_VERSION: str = "1.0.0"
APP_AUTHOR: str = "PDF on a Diet"

# Identificatore univoco dell'applicazione.
# Usato su Windows per l'AppUserModelID (icona corretta nella taskbar) e su
# macOS come CFBundleIdentifier del bundle .app.
APP_BUNDLE_ID: str = "com.pdfonadiet.app"

# Suffisso usato quando si salva nella stessa cartella del file originale.
COMPRESSED_SUFFIX: str = "_compressed"


# --------------------------------------------------------------------------- #
# Livelli di compressione
# --------------------------------------------------------------------------- #
class CompressionLevel(str, Enum):
    """Livelli di compressione esposti all'utente."""

    LIGHT = "light"
    NORMAL = "normal"
    MAXIMUM = "maximum"


@dataclass(frozen=True)
class CompressionProfile:
    """
    Profilo di compressione: incapsula i parametri Ghostscript per un dato livello.

    Attributi:
        key:            Identificatore del livello (CompressionLevel).
        title:          Nome mostrato nella UI.
        description:    Breve descrizione mostrata sotto il selettore.
        pdf_settings:   Preset Ghostscript "-dPDFSETTINGS" (/printer, /ebook, /screen...).
        image_dpi:      DPI target per il downsampling delle immagini a colori/grigi.
        mono_dpi:       DPI target per il downsampling delle immagini monocromatiche.
        jpeg_quality:   Qualità JPEG (0.0 - 1.0) applicata alle immagini ricompresse.
    """

    key: CompressionLevel
    title: str
    description: str
    pdf_settings: str
    image_dpi: int
    mono_dpi: int
    jpeg_quality: float


# Profili pronti all'uso, ordinati dal più leggero al più aggressivo.
COMPRESSION_PROFILES: dict[CompressionLevel, CompressionProfile] = {
    CompressionLevel.LIGHT: CompressionProfile(
        key=CompressionLevel.LIGHT,
        title="Leggera",
        description="Massima qualità visiva, riduzione minima del peso.",
        pdf_settings="/prepress",
        image_dpi=300,
        mono_dpi=1200,
        jpeg_quality=0.95,
    ),
    CompressionLevel.NORMAL: CompressionProfile(
        key=CompressionLevel.NORMAL,
        title="Normale (Consigliata)",
        description="Miglior bilanciamento tra qualità e riduzione del peso.",
        pdf_settings="/ebook",
        image_dpi=150,
        mono_dpi=600,
        jpeg_quality=0.80,
    ),
    CompressionLevel.MAXIMUM: CompressionProfile(
        key=CompressionLevel.MAXIMUM,
        title="Massima",
        description="Riduzione drastica del peso, ideale per email.",
        pdf_settings="/screen",
        image_dpi=72,
        mono_dpi=300,
        jpeg_quality=0.60,
    ),
}


# --------------------------------------------------------------------------- #
# Modalità di salvataggio
# --------------------------------------------------------------------------- #
class SaveMode(str, Enum):
    """Strategia con cui vengono salvati i file compressi."""

    SUFFIX = "suffix"          # Stessa cartella, con suffisso "_compressed".
    OUTPUT_FOLDER = "folder"   # Cartella di destinazione scelta dall'utente.
    OVERWRITE = "overwrite"    # Sovrascrive i file originali (con avviso).


# --------------------------------------------------------------------------- #
# Costanti UI
# --------------------------------------------------------------------------- #
WINDOW_MIN_WIDTH: int = 960
WINDOW_MIN_HEIGHT: int = 640
WINDOW_DEFAULT_WIDTH: int = 1080
WINDOW_DEFAULT_HEIGHT: int = 720

CORNER_RADIUS: int = 10
PAD: int = 12


@dataclass
class AppSettings:
    """Stato delle impostazioni selezionate dall'utente nella sessione corrente."""

    level: CompressionLevel = CompressionLevel.NORMAL
    save_mode: SaveMode = SaveMode.SUFFIX
    output_folder: str | None = None
    appearance: str = "System"  # "System" | "Dark" | "Light"
    extra_levels: list[str] = field(default_factory=list)
