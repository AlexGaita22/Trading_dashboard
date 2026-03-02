# Script de instalare dependențe pentru Trading Dashboard
# Rezolvă problemele SSL în MSYS2

Write-Host "=== Instalare Dependențe Trading Dashboard ===" -ForegroundColor Cyan

$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptPath

# Găsește Python din venv
$pythonPath = Join-Path $scriptPath "venv\bin\python.exe"
if (-not (Test-Path $pythonPath)) {
    $pythonPath = Join-Path $scriptPath "venv\Scripts\python.exe"
}

if (-not (Test-Path $pythonPath)) {
    Write-Host "EROARE: Nu s-a găsit venv! Rulează mai întâi:" -ForegroundColor Red
    Write-Host "  python -m venv venv" -ForegroundColor Yellow
    exit 1
}

Write-Host "Folosind Python: $pythonPath" -ForegroundColor Green

# Instalează pachete simple (fără build dependencies)
Write-Host "`n[1/3] Instalând pachete de bază..." -ForegroundColor Yellow
& $pythonPath -m pip install --upgrade pip
& $pythonPath -m pip install Flask flask-cors requests python-dotenv setuptools

# Încearcă să instaleze numpy/pandas/yfinance
Write-Host "`n[2/3] Instalând numpy, pandas, yfinance..." -ForegroundColor Yellow
Write-Host "NOTĂ: Dacă apare eroare SSL, vezi instrucțiunile de mai jos.`n" -ForegroundColor Yellow

# Opțiunea 1: Instalare normală
$error1 = $false
try {
    & $pythonPath -m pip install numpy pandas yfinance 2>&1 | Tee-Object -Variable pipOutput
    if ($LASTEXITCODE -ne 0) { $error1 = $true }
} catch {
    $error1 = $true
}

if ($error1) {
    Write-Host "`n[3/3] Instalare eșuată din cauza SSL/build dependencies." -ForegroundColor Red
    Write-Host "`nSOLUȚII ALTERNATIVE:" -ForegroundColor Yellow
    Write-Host "`n1. Folosește Python standard Windows (recomandat):" -ForegroundColor Cyan
    Write-Host "   - Descarcă Python de la python.org" -ForegroundColor White
    Write-Host "   - Creează un venv nou: python -m venv venv" -ForegroundColor White
    Write-Host "   - Rulează acest script din nou" -ForegroundColor White
    
    Write-Host "`n2. Configurează SSL pentru MSYS2:" -ForegroundColor Cyan
    Write-Host "   - Rulează în MSYS2 terminal:" -ForegroundColor White
    Write-Host "     pacman -S ca-certificates" -ForegroundColor White
    Write-Host "   - Sau configurează manual certificatele SSL" -ForegroundColor White
    
    Write-Host "`n3. Instalează manual din MSYS2:" -ForegroundColor Cyan
    Write-Host "   - Deschide MSYS2 UCRT64 terminal" -ForegroundColor White
    Write-Host "   - Rulează: pacman -S mingw-w64-ucrt-x86_64-python-numpy mingw-w64-ucrt-x86_64-python-pandas" -ForegroundColor White
    Write-Host "   - Apoi linkează în venv sau folosește Python din sistem" -ForegroundColor White
    
    Write-Host "`n4. Folosește conda (dacă este instalat):" -ForegroundColor Cyan
    Write-Host "   conda install numpy pandas" -ForegroundColor White
    Write-Host "   conda install -c conda-forge yfinance" -ForegroundColor White
    
    exit 1
} else {
    Write-Host "`n[3/3] Toate dependentele au fost instalate cu succes!" -ForegroundColor Green
    Write-Host "`nPoti porni aplicatia cu: .\start.ps1" -ForegroundColor Cyan
}
