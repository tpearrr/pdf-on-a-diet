<p align="center">
  <img src="assets/logo.png" alt="PDF on a Diet" width="140">
</p>

<h1 align="center">PDF on a Diet</h1>

<p align="center">
  Applicazione desktop <b>locale</b> per la compressione di file PDF, con interfaccia moderna
  (Dark/Light), batch processing asincrono e <b>nessun limite</b> di numero o dimensione dei file.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue" alt="Python">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4?logo=windows" alt="Windows">
  <img src="https://img.shields.io/badge/macOS-11%2B%20Intel%20%7C%20Apple%20Silicon-000000?logo=apple" alt="macOS">
  <img src="https://img.shields.io/badge/Licenza-MIT-green" alt="MIT">
</p>

---

## ✨ Caratteristiche

- **Drag & Drop** + selezione multipla di file PDF.
- **Lista file** con: nome, dimensione originale, stato, dimensione compressa e percentuale di risparmio.
- **3 livelli di compressione**: Leggera · Normale (consigliata) · Massima.
- **Elaborazione in background (threading)**: la UI non si blocca mai.
- **Gestione salvataggi**: suffisso `_compressed`, cartella dedicata, o sovrascrittura (con avviso).
- **Gestione errori robusta**: PDF protetti/corrotti segnalati riga per riga, nessun crash.
- **Tema** System / Dark / Light, con rilevamento automatico dell'aspetto di sistema.
- **Motore Ghostscript** per compressione avanzata, con **fallback automatico a `pypdf`** se Ghostscript non è installato.
- **100% locale**: nessun file lascia mai il tuo computer.
- **Multipiattaforma**: Windows, macOS (Intel e Apple Silicon) e Linux dallo stesso codice.

---

## 🚀 Avvio rapido

### 🪟 Windows

```powershell
git clone https://github.com/tpearrr/pdf-on-a-diet.git
cd pdf-on-a-diet

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python main.py
```

Oppure fai **doppio clic su `launch.vbs`** per avviare l'app senza finestra di console
(usa automaticamente `.venv` se presente, altrimenti il Python di sistema).

### 🍎 macOS

```bash
git clone https://github.com/tpearrr/pdf-on-a-diet.git
cd pdf-on-a-diet

chmod +x run_mac.command
./run_mac.command
```

`run_mac.command` è l'equivalente di `launch.vbs`: al primo avvio crea l'ambiente virtuale,
installa le dipendenze e lancia l'app. Poi puoi avviarlo con un **doppio clic dal Finder**.

> Il permesso di esecuzione è già registrato nel repository: il `chmod +x` serve solo se hai
> scaricato il progetto come archivio ZIP, formato che non conserva i permessi dei file.

Preferisci i passaggi manuali?

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

---

## 📋 Prerequisiti

| | Windows | macOS |
|---|---|---|
| **Python** | 3.10+ da [python.org](https://www.python.org/downloads/) (spunta *"Add Python to PATH"*) | 3.10+ da [python.org](https://www.python.org/downloads/) — consigliato, include già Tkinter |
| **Tkinter** | incluso nell'installer | incluso in python.org. Con Homebrew serve: `brew install python-tk` |
| **Ghostscript** *(consigliato)* | [ghostscript.com/releases](https://www.ghostscript.com/releases/gsdnld.html) — versione AGPL 64-bit | `brew install ghostscript` |

> Ghostscript è **opzionale**: senza di esso l'app funziona comunque con il fallback `pypdf`
> (compressione lossless, riduzione minore). Il pannello impostazioni mostra sempre quale
> motore è attivo e, se manca, il comando esatto per installarlo sul tuo sistema.

### Dove viene cercato Ghostscript

L'app lo individua automaticamente, in quest'ordine:

1. La variabile d'ambiente `GHOSTSCRIPT_PATH` (override esplicito).
2. Il `PATH` di sistema.
3. Le cartelle d'installazione tipiche della piattaforma:
   - **Windows**: `C:\Program Files\gs\gs<versione>\bin\gswin64c.exe`
   - **macOS**: `/opt/homebrew/bin` (Apple Silicon), `/usr/local/bin` (Intel), `/opt/local/bin` (MacPorts)
   - **Linux**: `/usr/bin`, `/usr/local/bin`, `/snap/bin`

> Il punto 3 è essenziale su macOS: un'app avviata dal Finder **non** eredita il `PATH`
> della shell, quindi la sola ricerca nel `PATH` non basterebbe a trovare il `gs` di Homebrew.

---

## 📦 Creare l'applicazione standalone

Entrambe le piattaforme usano lo **stesso** spec PyInstaller
([`packaging/pdf-on-a-diet.spec`](packaging/pdf-on-a-diet.spec)), che si adatta al sistema su cui gira.

### 🍎 macOS → `PDF on a Diet.app`

```bash
chmod +x build_mac.sh
./build_mac.sh              # -> dist/PDF on a Diet.app
./build_mac.sh --dmg        # -> aggiunge dist/PDF-on-a-Diet.dmg
```

Lo script si occupa di tutto: ambiente virtuale, dipendenze, generazione dell'icona `.icns`,
build del bundle, **firma ad-hoc** (`codesign --sign -`) e rimozione dell'attributo di
quarantena — i due passaggi che, su Apple Silicon, evitano l'errore
*«l'app è danneggiata o incompleta»* tipico dei bundle non firmati.

Per installarla:

```bash
cp -R "dist/PDF on a Diet.app" /Applications/
```

Al primo avvio, se macOS blocca l'app perché non proviene dall'App Store:
**clic destro sull'icona → Apri**, oppure *Impostazioni di Sistema → Privacy e sicurezza → Apri comunque*.

### 🪟 Windows → `PDF on a Diet.exe`

```powershell
.\build_windows.ps1         # -> dist\PDF on a Diet.exe
```

> Ghostscript **non** viene incluso nel pacchetto (licenza AGPL e dimensione): resta una
> dipendenza esterna da installare sul sistema di destinazione.

---

## 🎛️ Livelli di compressione

| Livello   | Preset Ghostscript | DPI immagini | Uso consigliato                          |
|-----------|--------------------|--------------|------------------------------------------|
| Leggera   | `/prepress`        | 300          | Massima qualità, riduzione minima        |
| Normale   | `/ebook`           | 150          | Bilanciamento qualità/peso (consigliata) |
| Massima   | `/screen`          | 72           | Email, peso minimo, qualità secondaria   |

I parametri sono definiti in [`src/config.py`](src/config.py) e facilmente personalizzabili.

> Se la compressione producesse un file **più grande** dell'originale (capita con PDF già
> ottimizzati), l'app conserva automaticamente l'originale.

---

## 🧱 Architettura del progetto

```
pdf-on-a-diet/
├── main.py                       # Entry point
├── launch.vbs                    # Avvio senza console su Windows (doppio clic)
├── run_mac.command               # Avvio su macOS (doppio clic dal Finder)
├── build_windows.ps1             # Build dell'eseguibile Windows
├── build_mac.sh                  # Build del bundle .app (+ DMG opzionale)
├── requirements.txt              # Dipendenze runtime
├── requirements-dev.txt          # Dipendenze di packaging (PyInstaller)
├── assets/
│   ├── logo.png                  # Logo sorgente (2048 px)
│   ├── icon.ico                  # Icona Windows (multi-risoluzione)
│   ├── icon.icns                 # Icona macOS (bundle .app)
│   └── icon.png                  # Icona finestra per Tk su macOS/Linux
├── packaging/
│   └── pdf-on-a-diet.spec        # Spec PyInstaller multipiattaforma
├── tools/
│   └── make_icons.py             # Rigenera ico/icns/png dal logo (multipiattaforma)
└── src/
    ├── config.py                 # Costanti, profili di compressione, impostazioni
    ├── app.py                    # Finestra principale (orchestrazione UI + worker)
    ├── core/                     # Logica di dominio (nessuna dipendenza dalla UI)
    │   ├── models.py             # PdfFile, FileStatus, utility dimensioni
    │   ├── platform_info.py      # Differenze Windows/macOS/Linux in un unico posto
    │   ├── ghostscript.py        # Rilevamento eseguibile Ghostscript
    │   ├── compressor.py         # Motore di compressione (Ghostscript + fallback)
    │   └── worker.py             # Thread di background per il batch
    └── ui/                       # Componenti grafici (customtkinter)
        ├── drop_zone.py          # Area Drag & Drop / Sfoglia
        ├── file_list.py          # Lista scorrevole + righe file
        └── settings_panel.py     # Pannello impostazioni laterale
```

**Principi di design**

- Separazione netta tra *core* (logica pura, testabile, senza UI) e *ui* (presentazione).
- Il worker comunica con la UI tramite callback marshalati sul main thread con `after()`,
  garantendo un'interfaccia sempre reattiva.
- **Tutte** le differenze fra sistemi operativi vivono in
  [`src/core/platform_info.py`](src/core/platform_info.py) (percorsi risorse, flag dei
  sottoprocessi) e nelle tabelle di ricerca di
  [`src/core/ghostscript.py`](src/core/ghostscript.py): nel resto del codice non ci sono
  `if` sul sistema operativo.

---

## 🛟 Risoluzione problemi

### Windows

| Problema | Soluzione |
|---|---|
| *"Ghostscript non trovato"* | Installa Ghostscript, oppure imposta `GHOSTSCRIPT_PATH` sul percorso di `gswin64c.exe`. |
| Il Drag & Drop non funziona | Verifica che `tkinterdnd2` sia installato. Il pulsante *"Sfoglia file…"* resta sempre disponibile. |
| `launch.vbs` non fa nulla | Controlla che esista `.venv\Scripts\pythonw.exe` oppure che `pythonw.exe` sia nel `PATH`. |

### macOS

| Problema | Soluzione |
|---|---|
| *"PDF on a Diet è danneggiata"* | Bundle non firmato: `xattr -cr "/Applications/PDF on a Diet.app"`, poi clic destro → Apri. |
| `ModuleNotFoundError: tkinter` | Il tuo Python non include Tk: `brew install python-tk`, oppure usa l'installer di python.org. |
| Ghostscript non rilevato nel `.app` | Le app avviate dal Finder non vedono il `PATH` della shell: installalo via Homebrew (percorso già coperto) o imposta `GHOSTSCRIPT_PATH`. |
| Il Dock mostra l'icona di Python | Normale quando l'app gira **da sorgente**: l'icona corretta arriva dal bundle `.app` (`./build_mac.sh`). |
| La finestra si apre dietro le altre | Già gestito: su macOS l'app si porta esplicitamente in primo piano all'avvio. |

### Entrambe

| Problema | Soluzione |
|---|---|
| *"PDF protetto da password"* | Il file è cifrato: rimuovi la protezione prima di comprimerlo. |
| *"PDF corrotto o illeggibile"* | Il file non è un PDF valido; gli altri file della coda vengono comunque elaborati. |
| Risparmio dello 0% | Il PDF è già ottimizzato (o contiene immagini incomprimibili): l'originale viene preservato. |

---

## 🎨 Rigenerare le icone

Modificato il logo? Rigenera tutti i formati con un solo comando, da qualsiasi sistema
operativo (non serve `iconutil` di macOS):

```bash
python tools/make_icons.py
```

---

## 📝 Licenza

Distribuito con licenza [MIT](LICENSE).

Ghostscript viene invocato come **processo esterno**: non è incluso nel pacchetto né
collegato staticamente, ed è distribuito sotto licenza AGPL. Se lo redistribuisci insieme
all'applicazione, verifica i termini della sua licenza.
