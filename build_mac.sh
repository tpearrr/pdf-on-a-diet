#!/usr/bin/env bash
#
# Costruisce "PDF on a Diet.app" per macOS.
#
# Uso:
#   chmod +x build_mac.sh
#   ./build_mac.sh            # genera dist/PDF on a Diet.app
#   ./build_mac.sh --dmg      # genera anche dist/PDF-on-a-Diet.dmg
#
# Requisiti: macOS 11+, Python 3.10+ con Tkinter, Xcode Command Line Tools.

set -euo pipefail

APP_NAME="PDF on a Diet"
DMG_NAME="PDF-on-a-Diet"
MIN_MINOR=10                  # versione minima supportata: 3.10

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

MAKE_DMG=0
[[ "${1:-}" == "--dmg" ]] && MAKE_DMG=1

info() { printf '\033[1;34m==>\033[0m %s\n' "$1"; }
warn() { printf '\033[1;33m[!]\033[0m %s\n' "$1"; }
fail() { printf '\033[1;31m[x]\033[0m %s\n' "$1" >&2; exit 1; }

# --------------------------------------------------------------------------- #
# 1. Controlli preliminari
# --------------------------------------------------------------------------- #
[[ "$(uname)" == "Darwin" ]] || fail "Questo script va eseguito su macOS."

# Individua un interprete adatto.
#
# Attenzione a /usr/bin/python3: su macOS e' il Python di sistema (3.9 nelle
# versioni recenti) e il suo Tkinter e' spesso assente o non funzionante. Per
# questo scorriamo prima le versioni piu' recenti e verifichiamo, per ognuna,
# sia la versione sia l'effettiva importabilita' di tkinter.
find_python() {
  local candidate version major minor
  for candidate in python3.14 python3.13 python3.12 python3.11 python3.10 python3; do
    command -v "$candidate" >/dev/null 2>&1 || continue

    version="$("$candidate" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null)" || continue
    major="${version%%.*}"
    minor="${version##*.}"
    [[ "$major" -eq 3 && "$minor" -ge "$MIN_MINOR" ]] || continue

    "$candidate" -c 'import tkinter' >/dev/null 2>&1 || continue

    echo "$candidate"
    return 0
  done
  return 1
}

PYTHON="$(find_python)" || fail "Nessun Python 3.${MIN_MINOR}+ con Tkinter trovato.
  - Consigliato: installa Python da https://www.python.org/downloads/ (include Tk).
  - Con Homebrew servono due pacchetti: brew install python python-tk"

info "Python: $PYTHON $("$PYTHON" -c 'import sys; print(sys.version.split()[0])')"

# --------------------------------------------------------------------------- #
# 2. Ambiente virtuale e dipendenze
# --------------------------------------------------------------------------- #
if [[ ! -x ".venv/bin/python" ]]; then
  info "Creazione ambiente virtuale (.venv)..."
  "$PYTHON" -m venv .venv
fi

# shellcheck source=/dev/null
source .venv/bin/activate

info "Installazione dipendenze runtime e di build..."
python -m pip install --upgrade pip --quiet
python -m pip install -r requirements.txt --quiet
python -m pip install -r requirements-dev.txt --quiet

# --------------------------------------------------------------------------- #
# 3. Icone
# --------------------------------------------------------------------------- #
if [[ ! -f "assets/icon.icns" ]]; then
  info "Generazione delle icone da assets/logo.png..."
  python tools/make_icons.py
fi

# --------------------------------------------------------------------------- #
# 4. Build
# --------------------------------------------------------------------------- #
info "Pulizia delle cartelle di output..."
rm -rf build dist

info "Build del bundle .app con PyInstaller..."
python -m PyInstaller --noconfirm --clean packaging/pdf-on-a-diet.spec

APP_PATH="dist/$APP_NAME.app"
[[ -d "$APP_PATH" ]] || fail "Build fallita: $APP_PATH non e' stato creato."

# PyInstaller lascia accanto al bundle anche la cartella onedir: superflua.
rm -rf "dist/$APP_NAME"

# --------------------------------------------------------------------------- #
# 5. Firma ad-hoc
#
# Su Apple Silicon un bundle non firmato viene bloccato da Gatekeeper con
# "l'app e' danneggiata o incompleta". La firma ad-hoc (-) risolve il problema
# in locale, senza bisogno di un Developer ID a pagamento.
# --------------------------------------------------------------------------- #
info "Firma ad-hoc del bundle..."
if ! codesign --force --deep --sign - "$APP_PATH" 2>/dev/null; then
  warn "codesign non disponibile. Se l'app non si apre esegui: xattr -cr \"$APP_PATH\""
fi
xattr -cr "$APP_PATH" 2>/dev/null || true

# Verifica che la firma sia valida (non blocca il build se manca codesign).
codesign --verify --deep "$APP_PATH" 2>/dev/null && info "Firma verificata." || true

# --------------------------------------------------------------------------- #
# 6. DMG opzionale
# --------------------------------------------------------------------------- #
if [[ "$MAKE_DMG" == "1" ]]; then
  info "Creazione dell'immagine disco..."
  STAGING="$(mktemp -d)"
  cp -R "$APP_PATH" "$STAGING/"
  ln -s /Applications "$STAGING/Applications"
  hdiutil create -volname "$APP_NAME" -srcfolder "$STAGING" -ov -format UDZO "dist/$DMG_NAME.dmg" >/dev/null
  rm -rf "$STAGING"
  info "DMG pronto: dist/$DMG_NAME.dmg"
fi

# --------------------------------------------------------------------------- #
# 7. Riepilogo
# --------------------------------------------------------------------------- #
SIZE="$(du -sh "$APP_PATH" | cut -f1)"
echo
info "Build completata: $APP_PATH ($SIZE)"
echo "    Per installare:  cp -R \"$APP_PATH\" /Applications/"
echo

GS_PATH="$(python -c 'from src.core.ghostscript import find_ghostscript; print(find_ghostscript() or "")')"
if [[ -z "$GS_PATH" ]]; then
  warn "Ghostscript non rilevato: l'app usera' il fallback pypdf (compressione ridotta)."
  echo "    Per la compressione completa:  brew install ghostscript"
else
  info "Ghostscript rilevato: $GS_PATH"
fi
