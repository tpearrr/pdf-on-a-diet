# -*- mode: python ; coding: utf-8 -*-
"""
Spec PyInstaller multipiattaforma di "PDF on a Diet".

Produce:
    * macOS   -> dist/PDF on a Diet.app   (bundle onedir + BUNDLE, icona .icns)
    * Windows -> dist/PDF on a Diet.exe   (eseguibile onefile, icona .ico)

Non invocare direttamente: usa gli script build_mac.sh / build_windows.ps1,
che verificano le dipendenze e ripuliscono le cartelle di output.

Nota: Ghostscript NON viene incluso nel pacchetto (licenza AGPL + dimensione).
Resta una dipendenza esterna; senza di esso l'app usa il fallback pypdf.
"""

import os
import sys

from PyInstaller.utils.hooks import collect_all

# --------------------------------------------------------------------------- #
# Percorsi e piattaforma
# --------------------------------------------------------------------------- #
# SPECPATH e' la cartella "packaging/"; la radice del progetto e' un livello sopra.
ROOT = os.path.dirname(SPECPATH)  # noqa: F821 - SPECPATH e' iniettato da PyInstaller
ASSETS = os.path.join(ROOT, "assets")

IS_MACOS = sys.platform == "darwin"
IS_WINDOWS = sys.platform.startswith("win")

APP_NAME = "PDF on a Diet"
APP_VERSION = "1.0.0"
BUNDLE_ID = "com.pdfonadiet.app"

# --------------------------------------------------------------------------- #
# Raccolta delle dipendenze "difficili"
#
# customtkinter e tkinterdnd2 caricano a runtime file di dati (temi JSON,
# librerie Tcl/Tk del drag & drop) che PyInstaller non trova per introspezione:
# collect_all li include esplicitamente.
# --------------------------------------------------------------------------- #
ctk_datas, ctk_binaries, ctk_hidden = collect_all("customtkinter")

try:
    dnd_datas, dnd_binaries, dnd_hidden = collect_all("tkinterdnd2")
except Exception:  # tkinterdnd2 assente: il drag & drop degrada elegantemente
    dnd_datas, dnd_binaries, dnd_hidden = [], [], []

# Le icone e il logo devono essere accanto all'eseguibile: l'app li risolve con
# resource_path(), che punta a sys._MEIPASS quando e' impacchettata.
app_datas = [(ASSETS, "assets")]

hidden = [
    "darkdetect",           # usato da customtkinter per il tema di sistema
    "PIL._tkinter_finder",  # ponte Pillow <-> Tk
]

# --------------------------------------------------------------------------- #
# Analisi
# --------------------------------------------------------------------------- #
a = Analysis(  # noqa: F821
    [os.path.join(ROOT, "main.py")],
    pathex=[ROOT],
    binaries=ctk_binaries + dnd_binaries,
    datas=app_datas + ctk_datas + dnd_datas,
    hiddenimports=hidden + ctk_hidden + dnd_hidden,
    hookspath=[],
    runtime_hooks=[],
    excludes=["pytest", "setuptools", "pip"],
    noarchive=False,
)

pyz = PYZ(a.pure)  # noqa: F821

# --------------------------------------------------------------------------- #
# macOS: onedir + bundle .app
# --------------------------------------------------------------------------- #
if IS_MACOS:
    exe = EXE(  # noqa: F821
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name=APP_NAME,
        debug=False,
        strip=False,
        upx=False,
        console=False,          # nessuna finestra di terminale
        argv_emulation=True,    # abilita "apri con" / drop sull'icona del Dock
        target_arch=None,       # architettura nativa della macchina di build
        codesign_identity=None,
        entitlements_file=None,
        icon=os.path.join(ASSETS, "icon.icns"),
    )

    coll = COLLECT(  # noqa: F821
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=False,
        name=APP_NAME,
    )

    app = BUNDLE(  # noqa: F821
        coll,
        name=APP_NAME + ".app",
        icon=os.path.join(ASSETS, "icon.icns"),
        bundle_identifier=BUNDLE_ID,
        version=APP_VERSION,
        info_plist={
            "CFBundleName": APP_NAME,
            "CFBundleDisplayName": APP_NAME,
            "CFBundleShortVersionString": APP_VERSION,
            "CFBundleVersion": APP_VERSION,
            "LSMinimumSystemVersion": "11.0",
            "LSApplicationCategoryType": "public.app-category.utilities",
            "NSHighResolutionCapable": True,
            # Necessario perche' il bundle segua il tema chiaro/scuro di sistema
            # invece di forzare l'aspetto Aqua chiaro.
            "NSRequiresAquaSystemAppearance": False,
            "NSHumanReadableCopyright": "PDF on a Diet - MIT License",
            # Dichiarando i PDF come tipo gestito, macOS abilita "Apri con..."
            # e il drop di file sull'icona nel Dock. I percorsi arrivano in
            # sys.argv grazie a argv_emulation e vengono precaricati in coda.
            "CFBundleDocumentTypes": [
                {
                    "CFBundleTypeName": "PDF document",
                    "CFBundleTypeRole": "Viewer",
                    "LSHandlerRank": "Alternate",
                    "LSItemContentTypes": ["com.adobe.pdf"],
                }
            ],
        },
    )

# --------------------------------------------------------------------------- #
# Windows: eseguibile singolo
# --------------------------------------------------------------------------- #
elif IS_WINDOWS:
    exe = EXE(  # noqa: F821
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        name=APP_NAME,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        upx_exclude=[],
        runtime_tmpdir=None,
        console=False,
        icon=os.path.join(ASSETS, "icon.ico"),
    )

# --------------------------------------------------------------------------- #
# Linux: eseguibile singolo senza icona embedded
# --------------------------------------------------------------------------- #
else:
    exe = EXE(  # noqa: F821
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        name="pdf-on-a-diet",
        debug=False,
        strip=False,
        upx=True,
        console=False,
    )
