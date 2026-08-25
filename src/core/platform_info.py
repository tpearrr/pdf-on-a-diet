"""
Informazioni sulla piattaforma di esecuzione.

Centralizza le differenze tra Windows, macOS e Linux (percorsi delle risorse,
flag dei sottoprocessi) così che il resto del codice resti privo di ``if``
sparsi sul sistema operativo.
"""

from __future__ import annotations

import os
import sys
from typing import Any


# --------------------------------------------------------------------------- #
# Rilevamento sistema operativo
# --------------------------------------------------------------------------- #
IS_WINDOWS: bool = sys.platform.startswith("win")
IS_MACOS: bool = sys.platform == "darwin"
IS_LINUX: bool = sys.platform.startswith("linux")

# True quando l'app gira come eseguibile impacchettato (PyInstaller).
IS_FROZEN: bool = bool(getattr(sys, "frozen", False))


# --------------------------------------------------------------------------- #
# Risorse (icone, asset) — funziona sia da sorgente sia da bundle PyInstaller
# --------------------------------------------------------------------------- #
def resource_root() -> str:
    """
    Restituisce la cartella che contiene le risorse dell'applicazione.

    - Da sorgente: la radice del progetto (la cartella che contiene ``main.py``).
    - Da bundle PyInstaller: la cartella temporanea ``sys._MEIPASS``.
    """
    if IS_FROZEN:
        # PyInstaller estrae i dati in _MEIPASS; in modalità onedir coincide
        # con la cartella dell'eseguibile.
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))

    # src/core/platform_info.py -> src/core -> src -> radice progetto
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(here))


def resource_path(*parts: str) -> str:
    """Compone un percorso assoluto verso una risorsa dell'applicazione."""
    return os.path.join(resource_root(), *parts)


# --------------------------------------------------------------------------- #
# Sottoprocessi
# --------------------------------------------------------------------------- #
# CREATE_NO_WINDOW: evita il lampo della finestra console su Windows.
_CREATE_NO_WINDOW = 0x08000000


def subprocess_kwargs() -> dict[str, Any]:
    """
    Argomenti aggiuntivi da passare a ``subprocess.run``/``Popen`` per lanciare
    un processo figlio senza finestre visibili.

    Su Windows imposta ``creationflags=CREATE_NO_WINDOW``; su macOS e Linux
    restituisce un dizionario vuoto (il parametro non è supportato).
    """
    if IS_WINDOWS:
        return {"creationflags": _CREATE_NO_WINDOW}
    return {}
