"""
Entry point di "PDF on a Diet".

Esegui con:
    python main.py                       # avvio normale
    python main.py doc1.pdf doc2.pdf     # con file gia' in coda

I file passati come argomento vengono precaricati nella lista. Lo stesso
meccanismo serve l'integrazione con il sistema operativo: "Apri con..." su
Windows e il drop di PDF sull'icona del Dock su macOS.
"""

from __future__ import annotations

import sys


def main() -> int:
    """Avvia l'applicazione, gestendo le dipendenze mancanti in modo amichevole."""
    try:
        from src.app import run
    except ImportError as exc:
        # Messaggio chiaro se le dipendenze non sono installate.
        print(
            "Errore: dipendenze mancanti.\n"
            f"Dettaglio: {exc}\n\n"
            "Installa le dipendenze con:\n"
            "    pip install -r requirements.txt",
            file=sys.stderr,
        )
        return 1

    # sys.argv[1:] contiene i PDF passati dal sistema operativo (o dalla shell).
    run(initial_files=sys.argv[1:])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
