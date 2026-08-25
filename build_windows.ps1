<#
.SYNOPSIS
    Costruisce l'eseguibile Windows di "PDF on a Diet".

.DESCRIPTION
    Individua un interprete Python valido, crea l'ambiente virtuale se assente,
    installa le dipendenze, genera le icone e produce un eseguibile singolo
    con PyInstaller.

.EXAMPLE
    .\build_windows.ps1
    # -> dist\PDF on a Diet.exe

.NOTES
    Requisiti: Windows 10/11, Python 3.10+.
    Ghostscript NON viene incluso: resta una dipendenza esterna.
#>

$ErrorActionPreference = "Stop"

$AppName = "PDF on a Diet"
$MinMinor = 10          # versione minima supportata: 3.10
$ProjectDir = $PSScriptRoot
Set-Location $ProjectDir

function Write-Info { param($m) Write-Host "==> $m" -ForegroundColor Cyan }
function Write-Warn { param($m) Write-Host "[!] $m" -ForegroundColor Yellow }
function Write-Fail { param($m) Write-Host "[x] $m" -ForegroundColor Red; exit 1 }

# --------------------------------------------------------------------------- #
# 1. Individuazione di un Python funzionante
#
# Attenzione: su Windows 10/11 il comando "python" e' spesso un alias del
# Microsoft Store che NON esegue nulla e stampa solo un invito a installare
# Python. Get-Command lo trova comunque: per questo ogni candidato viene
# verificato eseguendolo davvero e leggendone la versione.
# --------------------------------------------------------------------------- #
function Resolve-Python {
    $candidates = @(
        @{ Exe = "python";  Prefix = @() },
        @{ Exe = "py";      Prefix = @("-3") },
        @{ Exe = "python3"; Prefix = @() }
    )

    foreach ($c in $candidates) {
        if (-not (Get-Command $c.Exe -ErrorAction SilentlyContinue)) { continue }

        $probe = $c.Prefix + @("-c", "import sys; print('%d.%d' % sys.version_info[:2])")
        try {
            $out = & $c.Exe @probe 2>$null
        } catch {
            continue
        }

        # Lo stub dello Store esce con codice != 0 e non produce output valido.
        if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($out)) { continue }

        $version = "$out".Trim()
        $parts = $version.Split(".")
        if ($parts.Count -lt 2) { continue }

        $major = [int]$parts[0]
        $minor = [int]$parts[1]
        if ($major -gt 3 -or ($major -eq 3 -and $minor -ge $MinMinor)) {
            return @{ Exe = $c.Exe; Prefix = $c.Prefix; Version = $version }
        }

        Write-Warn "$($c.Exe) e' Python ${version}: troppo vecchio (serve 3.$MinMinor+). Provo il candidato successivo."
    }

    return $null
}

# --------------------------------------------------------------------------- #
# 2. Ambiente virtuale e dipendenze
#
# Se .venv esiste ed e' funzionante lo usiamo direttamente: non serve un Python
# di sistema, e non ha senso fallire per la sua assenza.
# --------------------------------------------------------------------------- #
$venvPython = Join-Path $ProjectDir ".venv\Scripts\python.exe"

if (Test-Path $venvPython) {
    $venvVersion = & $venvPython -c "import sys; print(sys.version.split()[0])"
    Write-Info "Ambiente virtuale esistente: Python $venvVersion"
} else {
    $py = Resolve-Python
    if (-not $py) {
        Write-Fail @"
Nessun Python 3.$MinMinor+ funzionante trovato.
  - Installalo da https://www.python.org/downloads/ spuntando "Add Python to PATH".
  - Se "python" apre il Microsoft Store, disattiva l'alias in
    Impostazioni > App > Impostazioni avanzate app > Alias di esecuzione app.
"@
    }
    Write-Info "Python rilevato: $($py.Version) (comando: $($py.Exe) $($py.Prefix -join ' '))"

    # Tkinter non e' incluso in tutte le distribuzioni Python.
    # Il try/catch e' necessario: con $ErrorActionPreference = "Stop", PowerShell 7.4+
    # trasforma l'uscita non-zero di un comando nativo in un errore terminante.
    $hasTk = $true
    try {
        & $py.Exe @($py.Prefix + @("-c", "import tkinter")) 2>$null | Out-Null
        if ($LASTEXITCODE -ne 0) { $hasTk = $false }
    } catch {
        $hasTk = $false
    }
    if (-not $hasTk) {
        Write-Fail "Il tuo Python non include Tkinter. Reinstallalo dall'installer ufficiale di python.org (spuntando 'tcl/tk and IDLE')."
    }

    Write-Info "Creazione ambiente virtuale (.venv)..."
    & $py.Exe @($py.Prefix + @("-m", "venv", ".venv"))
    if (-not (Test-Path $venvPython)) { Write-Fail "Creazione di .venv fallita." }
}

Write-Info "Installazione dipendenze runtime e di build..."
& $venvPython -m pip install --upgrade pip --quiet
& $venvPython -m pip install -r requirements.txt --quiet
& $venvPython -m pip install -r requirements-dev.txt --quiet

# --------------------------------------------------------------------------- #
# 3. Icone
# --------------------------------------------------------------------------- #
if (-not (Test-Path "assets\icon.ico")) {
    Write-Info "Generazione delle icone da assets\logo.png..."
    & $venvPython tools\make_icons.py
}

# --------------------------------------------------------------------------- #
# 4. Build
# --------------------------------------------------------------------------- #
Write-Info "Pulizia delle cartelle di output..."
Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue

Write-Info "Build dell'eseguibile con PyInstaller..."
& $venvPython -m PyInstaller --noconfirm --clean packaging\pdf-on-a-diet.spec

$exePath = Join-Path $ProjectDir "dist\$AppName.exe"
if (-not (Test-Path $exePath)) { Write-Fail "Build fallita: $exePath non e' stato creato." }

$sizeMb = [math]::Round((Get-Item $exePath).Length / 1MB, 1)
Write-Host ""
Write-Info "Build completata: dist\$AppName.exe ($sizeMb MB)"
Write-Host ""

# --------------------------------------------------------------------------- #
# 5. Avviso su Ghostscript
# --------------------------------------------------------------------------- #
$gs = & $venvPython -c "from src.core.ghostscript import find_ghostscript; print(find_ghostscript() or '')"
if ([string]::IsNullOrWhiteSpace($gs)) {
    Write-Warn "Ghostscript non rilevato: l'app usera' il fallback pypdf (compressione ridotta)."
    Write-Host "    Scaricalo da: https://www.ghostscript.com/releases/gsdnld.html"
} else {
    Write-Info "Ghostscript rilevato: $gs"
}
