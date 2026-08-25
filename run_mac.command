#!/usr/bin/env bash
#
# Avvio rapido di "PDF on a Diet" su macOS, direttamente dai sorgenti.
#
# E' l'equivalente di launch.vbs su Windows: dopo un primo
# "chmod +x run_mac.command" puoi lanciarlo con un doppio clic dal Finder.
# Al primo avvio crea l'ambiente virtuale e installa le dipendenze.

set -euo pipefail

MIN_MINOR=10                  # versione minima supportata: 3.10

# Il doppio clic dal Finder parte dalla home dell'utente: ci spostiamo nella
# cartella del progetto.
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

info() { printf '\033[1;34m==>\033[0m %s\n' "$1"; }

# Con l'avvio da Finder la finestra si chiude subito: teniamola aperta sugli
# errori, altrimenti il messaggio sarebbe illeggibile.
fail() {
  printf '\033[1;31m[x]\033[0m %s\n' "$1" >&2
  read -r -p "Premi Invio per chiudere..."
  exit 1
}

# Cerca un Python 3.10+ che includa Tkinter, dal piu' recente al piu' vecchio.
# /usr/bin/python3 (il Python di sistema, 3.9) viene scartato di proposito: la
# sua build di Tk e' assente o inaffidabile.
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

# Se l'ambiente virtuale esiste gia', usiamolo e salta ogni controllo.
if [[ -x ".venv/bin/python" ]]; then
  # shellcheck source=/dev/null
  source .venv/bin/activate
else
  PYTHON="$(find_python)" || fail "Nessun Python 3.${MIN_MINOR}+ con Tkinter trovato.
  - Consigliato: installa Python da https://www.python.org/downloads/ (include Tk).
  - Con Homebrew servono due pacchetti: brew install python python-tk"

  info "Primo avvio: creazione dell'ambiente virtuale con $PYTHON..."
  "$PYTHON" -m venv .venv
  # shellcheck source=/dev/null
  source .venv/bin/activate

  info "Installazione delle dipendenze..."
  python -m pip install --upgrade pip --quiet
  python -m pip install -r requirements.txt --quiet
fi

info "Avvio di PDF on a Diet..."
# "$@" propaga eventuali PDF passati come argomento: vengono precaricati in coda.
exec python main.py "$@"
