# One-click installer build script for Screenly (PyInstaller + Inno Setup 6)
param(
    [switch]$SkipExeBuild
)

$ErrorActionPreference = "Stop"

# Read version from app/__init__.py
$initFile = Join-Path $PSScriptRoot "app\__init__.py"
$versionMatch = Select-String -Path $initFile -Pattern '__version__\s*=\s*"([^"]+)"'
if (-not $versionMatch) {
    throw "Не удалось прочитать __version__ из $initFile"
}
$appVersion = $versionMatch.Matches[0].Groups[1].Value

# Locate Python interpreter
$pythonExe = (Get-Command python -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
if (-not $pythonExe -or $pythonExe -like "*WindowsApps*") {
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python311\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python313\python.exe")
    )
    $pythonExe = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}

$sourceExe = Join-Path $PSScriptRoot "Screenly.exe"

if (-not $SkipExeBuild) {
    if (-not $pythonExe) {
        throw "Python не найден в PATH. Укажите -SkipExeBuild, если Screenly.exe уже собран."
    }
    Write-Host "==> 1/3 Генерация иконки assets\app_icon.ico..." -ForegroundColor Cyan
    & $pythonExe (Join-Path $PSScriptRoot "scripts\generate_icon.py")
    if ($LASTEXITCODE -ne 0) { throw "Ошибка генерации иконки." }

    Write-Host "==> 2/3 Сборка Screenly.exe..." -ForegroundColor Cyan
    & $pythonExe -m PyInstaller --noconfirm --clean (Join-Path $PSScriptRoot "Screenly.spec")
    if ($LASTEXITCODE -ne 0) { throw "Ошибка сборки PyInstaller." }

    $distExe = Join-Path $PSScriptRoot "dist\Screenly.exe"
    if (-not (Test-Path $distExe)) {
        throw "Сборка завершилась без создания $distExe"
    }

    try {
        Copy-Item -Force $distExe $sourceExe -ErrorAction Stop
        Remove-Item -Force $distExe
    } catch {
        Write-Warning "Не удалось обновить $sourceExe (вероятно, Screenly.exe сейчас запущен в трее). Установщик будет собран напрямую из свежей сборки $distExe."
        $sourceExe = $distExe
    }
}

if (-not (Test-Path $sourceExe)) {
    throw "Файл $sourceExe не найден. Запустите без -SkipExeBuild."
}

# Locate Inno Setup 6 compiler (ISCC.exe)
$iscc = (Get-Command ISCC.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
if (-not $iscc) {
    $isccCandidates = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"),
        "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        "C:\Program Files\Inno Setup 6\ISCC.exe"
    )
    $iscc = $isccCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $iscc) {
    throw "Inno Setup 6 (ISCC.exe) не найден. Установите Inno Setup 6 с https://jrsoftware.org/isinfo.php"
}

Write-Host "==> 3/3 Компиляция установщика Screenly-Setup-$appVersion.exe (Inno Setup)..." -ForegroundColor Cyan
$issPath = Join-Path $PSScriptRoot "installer\Screenly.iss"
& $iscc "/DAppVersion=$appVersion" "/DSourceExe=$sourceExe" $issPath
if ($LASTEXITCODE -ne 0) {
    throw "Ошибка компиляции Inno Setup (код $LASTEXITCODE)."
}

$setupExe = Join-Path $PSScriptRoot "Screenly-Setup-$appVersion.exe"
if (Test-Path $setupExe) {
    $sizeMB = [math]::Round((Get-Item $setupExe).Length / 1MB, 2)
    Write-Host "Готово! Установщик собран: $setupExe ($sizeMB МБ)" -ForegroundColor Green
} else {
    throw "Ожидаемый файл установщика не найден: $setupExe"
}
