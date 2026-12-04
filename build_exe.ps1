# One-click build script for Screenly.exe
$ErrorActionPreference = "Stop"

Write-Host "==> 1/2 Генерация иконки assets\app_icon.ico..." -ForegroundColor Cyan
python scripts\generate_icon.py

Write-Host "==> 2/2 Сборка Screenly.exe..." -ForegroundColor Cyan
python -m PyInstaller --noconfirm --clean Screenly.spec

$distExe = Join-Path $PSScriptRoot "dist\Screenly.exe"
$rootExe = Join-Path $PSScriptRoot "Screenly.exe"
if (Test-Path $distExe) {
    Copy-Item -Force $distExe $rootExe
    Remove-Item -Force $distExe
    $sizeMB = [math]::Round((Get-Item $rootExe).Length / 1MB, 2)
    Write-Host "Готово! Файл собран: $rootExe ($sizeMB МБ)" -ForegroundColor Green
} else {
    throw "Сборка завершилась без создания $distExe"
}
