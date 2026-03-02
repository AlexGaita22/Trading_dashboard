# Script PowerShell pentru instalarea dependențelor
# Rulează: .\install.ps1

Write-Host "Actualizare setuptools și wheel..." -ForegroundColor Yellow
python -m pip install --upgrade setuptools wheel pip

Write-Host "`nInstalare dependențe..." -ForegroundColor Yellow
python -m pip install -r requirements.txt

Write-Host "`n✅ Instalare completă!" -ForegroundColor Green

