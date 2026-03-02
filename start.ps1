# Script de pornire pentru Trading Dashboard
# Activează venv și pornește aplicația Flask

Write-Host "=== Trading Dashboard - Pornire ===" -ForegroundColor Cyan

# Navighează la directorul aplicației
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptPath

# Verifică dacă venv există
if (-not (Test-Path "venv")) {
    Write-Host "Creând virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

# Activează venv (folosind Python direct din venv)
$pythonPath = Join-Path $scriptPath "venv\bin\python.exe"
if (-not (Test-Path $pythonPath)) {
    $pythonPath = Join-Path $scriptPath "venv\Scripts\python.exe"
}

if (-not (Test-Path $pythonPath)) {
    Write-Host "EROARE: Nu s-a găsit Python în venv!" -ForegroundColor Red
    exit 1
}

# Verifică dependențele critice
Write-Host "Verificând dependențele..." -ForegroundColor Yellow
$missingDeps = @()

$deps = @("flask", "numpy", "pandas", "yfinance")
foreach ($dep in $deps) {
    $result = & $pythonPath -c "import $dep" 2>&1
    if ($LASTEXITCODE -ne 0) {
        $missingDeps += $dep
        Write-Host "  [X] $dep - LIPSESTE" -ForegroundColor Red
    } else {
        Write-Host "  [OK] $dep" -ForegroundColor Green
    }
}

if ($missingDeps.Count -gt 0) {
    Write-Host "`n========================================" -ForegroundColor Red
    Write-Host "EROARE: Lipsesc dependentele critice!" -ForegroundColor Red
    Write-Host "========================================`n" -ForegroundColor Red
    
    if ($missingDeps -contains "numpy" -or $missingDeps -contains "pandas") {
        Write-Host "SOLUTIE PENTRU MSYS2:" -ForegroundColor Yellow
        Write-Host "`n1. Deschide MSYS2 UCRT64 terminal" -ForegroundColor Cyan
        Write-Host "2. Ruleaza:" -ForegroundColor Cyan
        Write-Host "   pacman -S mingw-w64-ucrt-x86_64-python-numpy" -ForegroundColor White
        Write-Host "   pacman -S mingw-w64-ucrt-x86_64-python-pandas" -ForegroundColor White
        Write-Host "`n3. Apoi instaleaza restul:" -ForegroundColor Cyan
        Write-Host "   & `"$pythonPath`" -m pip install Flask flask-cors yfinance requests python-dotenv" -ForegroundColor White
        Write-Host "`nSAU foloseste Python standard Windows (recomandat):" -ForegroundColor Yellow
        Write-Host "   - Descarca de la python.org" -ForegroundColor White
        Write-Host "   - Creeaza venv nou: python -m venv venv" -ForegroundColor White
        Write-Host "   - Instaleaza: pip install -r requirements.txt" -ForegroundColor White
    } else {
        Write-Host "Instaleaza dependentele lipsa:" -ForegroundColor Yellow
        Write-Host "   & `"$pythonPath`" -m pip install $($missingDeps -join ' ')" -ForegroundColor White
    }
    
    Write-Host "`nRuleaza: .\check_and_start.ps1 pentru verificare completa" -ForegroundColor Cyan
    exit 1
}

# Pornește aplicația
Write-Host "`nPornind serverul Flask..." -ForegroundColor Green
Write-Host "Serverul va rula la: http://localhost:5000" -ForegroundColor Cyan
Write-Host "Apasă Ctrl+C pentru a opri serverul.`n" -ForegroundColor Yellow

& $pythonPath app.py
