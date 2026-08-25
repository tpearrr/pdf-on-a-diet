"""
Generatore degli asset iconografici di "PDF on a Diet".

Partendo da ``assets/logo.png`` produce, in modo **multipiattaforma** (funziona
su Windows, macOS e Linux, senza bisogno di ``iconutil``):

    assets/icon.ico    icona Windows (multi-risoluzione, 16 -> 256 px)
    assets/icon.icns   icona macOS   (bundle .app, fino a 1024 px)
    assets/icon.png    icona finestra per Tk su macOS/Linux (512 px)

Uso:
    python tools/make_icons.py

Richiede solo Pillow (gia' presente in requirements.txt).
"""

from __future__ import annotations

import os
import sys

try:
    from PIL import Image
except ImportError:
    sys.exit("Pillow non installato. Esegui: pip install -r requirements.txt")


# Cartelle di progetto (questo script vive in tools/).
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

SOURCE_LOGO = os.path.join(ASSETS, "logo.png")

# Risoluzioni incluse nel file .ico di Windows.
ICO_SIZES = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]

# Lato dell'icona PNG usata da Tk per la finestra su macOS/Linux.
WINDOW_ICON_SIZE = 512

# Lato massimo dell'icona macOS (Pillow genera internamente le varianti).
ICNS_SIZE = 1024


def load_logo() -> Image.Image:
    """Carica il logo sorgente normalizzandolo a RGBA quadrato."""
    if not os.path.isfile(SOURCE_LOGO):
        sys.exit(f"Logo sorgente non trovato: {SOURCE_LOGO}")

    logo = Image.open(SOURCE_LOGO).convert("RGBA")
    if logo.width != logo.height:
        # Le icone devono essere quadrate: centriamo su un canvas trasparente.
        side = max(logo.size)
        canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        canvas.paste(logo, ((side - logo.width) // 2, (side - logo.height) // 2))
        logo = canvas
    return logo


def write_ico(logo: Image.Image) -> str:
    """Scrive l'icona multi-risoluzione per Windows."""
    path = os.path.join(ASSETS, "icon.ico")
    logo.save(path, format="ICO", sizes=ICO_SIZES)
    return path


def write_icns(logo: Image.Image) -> str:
    """
    Scrive l'icona per il bundle macOS.

    Pillow (>= 8) sa serializzare il container ICNS in puro Python, quindi il
    file puo' essere generato anche da Windows o Linux.
    """
    path = os.path.join(ASSETS, "icon.icns")
    square = logo.resize((ICNS_SIZE, ICNS_SIZE), Image.LANCZOS)
    square.save(path, format="ICNS")
    return path


def write_window_png(logo: Image.Image) -> str:
    """Scrive il PNG usato da ``iconphoto`` di Tk su macOS/Linux."""
    path = os.path.join(ASSETS, "icon.png")
    logo.resize((WINDOW_ICON_SIZE, WINDOW_ICON_SIZE), Image.LANCZOS).save(
        path, format="PNG", optimize=True
    )
    return path


def main() -> int:
    logo = load_logo()
    print(f"Logo sorgente: {SOURCE_LOGO} ({logo.width}x{logo.height})")

    for writer in (write_ico, write_icns, write_window_png):
        produced = writer(logo)
        size_kb = os.path.getsize(produced) / 1024
        print(f"  generato {os.path.relpath(produced, ROOT)} ({size_kb:.0f} KB)")

    print("Asset iconografici aggiornati.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
