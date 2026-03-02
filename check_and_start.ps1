# Script care verifica dependentele si porneste aplicatia
# Daca lipsesc numpy/pandas, ofera instructiuni clare

Write-Host "=== Trading Dashboard - Verificare si Pornire ===" -ForegroundColor Cyan

$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptPath

# Gaseste Python din venv
$pythonPath = Join-Path $scriptPath "venv\bin\python.exe"
if (-not (Test-Path $pythonPath)) {
    $pythonPath = Join-Path $scriptPath "venv\Scripts\python.exe"
}

if (-not (Test-Path $pythonPath)) {
    Write-Host "EROARE: Nu s-a gasit venv! Creeaza unul cu: python -m venv venv" -ForegroundColor Red
    exit 1
}

Write-Host "Verificand dependentele..." -ForegroundColor Yellow

# Verifica dependentele critice
$missing = @()
$installed = @()

$deps = @("flask", "numpy", "pandas", "yfinance")

foreach ($dep in $deps) {
    $result = & $pythonPath -c "import $dep" 2>&1
    if ($LASTEXITCODE -eq 0) {
        $installed += $dep
        Write-Host "  [OK] $dep" -ForegroundColor Green
    } else {
        $missing += $dep
        Write-Host "  [X] $dep - LIPSESTE" -ForegroundColor Red
    }
}

if ($missing.Count -gt 0) {
    Write-Host "`n========================================" -ForegroundColor Red
    Write-Host "EROARE: Lipsesc dependentele critice!" -ForegroundColor Red
    Write-Host "========================================`n" -ForegroundColor Red
    
    if ($missing -contains "numpy" -or $missing -contains "pandas") {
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
        Write-Host "   & `"$pythonPath`" -m pip install $($missing -join ' ')" -ForegroundColor White
    }
    
    exit 1
}

Write-Host "`nToate dependentele sunt instalate! Pornind aplicatia...`n" -ForegroundColor Green
Write-Host "Serverul va rula la: http://localhost:5000" -ForegroundColor Cyan
Write-Host "Apasa Ctrl+C pentru a opri.`n" -ForegroundColor Yellow

& $pythonPath app.py
