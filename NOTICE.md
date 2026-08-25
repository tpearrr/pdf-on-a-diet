# Note sulle licenze delle dipendenze

PDF on a Diet è distribuito con licenza [MIT](LICENSE). Le dipendenze e gli
strumenti esterni che utilizza mantengono le proprie licenze.

## Ghostscript (AGPL)

Ghostscript è il motore di compressione principale, ma **non** viene incluso nel
pacchetto né collegato staticamente: l'applicazione lo invoca come **processo
esterno** tramite `subprocess`, se presente sul sistema.

Ghostscript è distribuito da Artifex sotto licenza **AGPL v3** (con licenze
commerciali disponibili separatamente). Se lo redistribuisci insieme
all'applicazione — per esempio includendone il binario in un installer — verifica
i termini della licenza AGPL, che si applicano alla distribuzione di Ghostscript
stesso.

Senza Ghostscript l'applicazione resta funzionante usando il fallback `pypdf`.

## Dipendenze Python

| Pacchetto        | Licenza    |
|------------------|------------|
| `customtkinter`  | MIT        |
| `tkinterdnd2`    | MIT        |
| `pypdf`          | BSD-3      |
| `Pillow`         | MIT-CMU    |
| `pyinstaller`    | GPL v2 con eccezione per gli eseguibili generati |

> L'eccezione della licenza di PyInstaller consente di distribuire gli
> eseguibili prodotti sotto i termini che preferisci, inclusi quelli
> proprietari: la GPL si applica a PyInstaller stesso, non all'output.
