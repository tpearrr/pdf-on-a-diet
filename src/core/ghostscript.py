"""
Rilevamento e gestione dell'eseguibile Ghostscript.

Ghostscript è il motore principale di compressione: offre downsampling delle
immagini, ricompressione JPEG e ottimizzazione di font/metadati. Questo modulo
lo localizza in modo robusto su **Windows, macOS e Linux**.

Nota su macOS: un'app avviata dal Finder (bundle ``.app``) **non** eredita il
``PATH`` della shell, quindi ``shutil.which`` da solo non basta. Per questo
vengono ispezionate anche le cartelle d'installazione tipiche di Homebrew e
MacPorts.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from functools import lru_cache

from .platform_info import IS_MACOS, IS_WINDOWS, subprocess_kwargs


# Nomi tipici dell'eseguibile Ghostscript, in ordine di preferenza per piattaforma.
if IS_WINDOWS:
    _CANDIDATE_NAMES: tuple[str, ...] = ("gswin64c.exe", "gswin32c.exe", "gs")
else:
    # Su Unix l'unico nome è "gs" ("gsc" esiste solo su alcuni port).
    _CANDIDATE_NAMES = ("gs",)


# Cartelle d'installazione tipiche da scandagliare come fallback.
_WINDOWS_INSTALL_DIRS: tuple[str, ...] = (
    r"C:\Program Files\gs",
    r"C:\Program Files (x86)\gs",
)

# macOS: Homebrew (Apple Silicon e Intel), MacPorts, installer ufficiale .pkg.
_MACOS_BIN_DIRS: tuple[str, ...] = (
    "/opt/homebrew/bin",       # Homebrew su Apple Silicon (M1/M2/M3/M4)
    "/usr/local/bin",          # Homebrew su Intel + installer ufficiale
    "/opt/local/bin",          # MacPorts
    "/sw/bin",                 # Fink (storico)
    "/usr/bin",
)

# Linux: percorsi standard e Snap.
_LINUX_BIN_DIRS: tuple[str, ...] = (
    "/usr/bin",
    "/usr/local/bin",
    "/snap/bin",
    "/var/lib/flatpak/exports/bin",
)


@lru_cache(maxsize=1)
def find_ghostscript() -> str | None:
    """
    Individua il percorso assoluto dell'eseguibile Ghostscript.

    Strategia di ricerca:
        1. Variabile d'ambiente esplicita ``GHOSTSCRIPT_PATH``.
        2. ``PATH`` di sistema (via shutil.which).
        3. Cartelle d'installazione standard della piattaforma corrente
           (Program Files su Windows, Homebrew/MacPorts su macOS, ecc.).

    Returns:
        Percorso assoluto dell'eseguibile, oppure None se non trovato.
    """
    # 1) Override esplicito tramite variabile d'ambiente.
    env_path = os.environ.get("GHOSTSCRIPT_PATH")
    if env_path and os.path.isfile(env_path):
        return env_path

    # 2) PATH di sistema.
    for name in _CANDIDATE_NAMES:
        found = shutil.which(name)
        if found:
            return found

    # 3) Cartelle d'installazione tipiche della piattaforma.
    if IS_WINDOWS:
        return _search_windows_install_dirs()
    return _search_unix_bin_dirs()


def _search_windows_install_dirs() -> str | None:
    r"""Scansiona le installazioni Windows (``C:\Program Files\gs\gs<ver>\bin``)."""
    for base in _WINDOWS_INSTALL_DIRS:
        if not os.path.isdir(base):
            continue
        try:
            version_dirs = sorted(os.listdir(base), reverse=True)
        except OSError:
            continue
        for version_dir in version_dirs:
            bin_dir = os.path.join(base, version_dir, "bin")
            for name in _CANDIDATE_NAMES:
                candidate = os.path.join(bin_dir, name)
                if os.path.isfile(candidate):
                    return candidate
    return None


def _search_unix_bin_dirs() -> str | None:
    """Cerca ``gs`` nelle cartelle binarie tipiche di macOS/Linux."""
    bin_dirs = _MACOS_BIN_DIRS if IS_MACOS else _LINUX_BIN_DIRS
    for bin_dir in bin_dirs:
        candidate = os.path.join(bin_dir, "gs")
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return None


def is_ghostscript_available() -> bool:
    """Indica se Ghostscript è disponibile sul sistema."""
    return find_ghostscript() is not None


def ghostscript_version() -> str | None:
    """
    Restituisce la versione di Ghostscript installata, o None se non disponibile.
    """
    gs = find_ghostscript()
    if not gs:
        return None
    try:
        result = subprocess.run(
            [gs, "--version"],
            capture_output=True,
            text=True,
            timeout=10,
            **subprocess_kwargs(),
        )
        return result.stdout.strip() or None
    except (subprocess.SubprocessError, OSError):
        return None


def install_hint() -> str:
    """
    Suggerimento d'installazione specifico per la piattaforma corrente,
    mostrato nella UI quando Ghostscript non viene trovato.
    """
    if IS_MACOS:
        return "Installa con: brew install ghostscript"
    if IS_WINDOWS:
        return "Scarica Ghostscript da ghostscript.com/releases"
    return "Installa con: sudo apt install ghostscript"
