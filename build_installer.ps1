# Build Screenly.exe and the Inno Setup 6 installer
param(
    [switch]$SkipExeBuild
)

$ErrorActionPreference = "Stop"

$initFile = Join-Path $PSScriptRoot "app\__init__.py"
$versionMatch = Select-String -Path $initFile -Pattern '__version__\s*=\s*"([^"]+)"'
if (-not $versionMatch) {
    throw "Could not read __version__ from $initFile"
}
$appVersion = $versionMatch.Matches[0].Groups[1].Value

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
        throw "Python not found in PATH. Pass -SkipExeBuild if Screenly.exe is already built."
    }
    Write-Host "[1/3] Generating assets\app_icon.ico..." -ForegroundColor Cyan
    & $pythonExe (Join-Path $PSScriptRoot "scripts\generate_icon.py")
    if ($LASTEXITCODE -ne 0) { throw "Icon generation failed." }

    Write-Host "[2/3] Building Screenly.exe..." -ForegroundColor Cyan
    & $pythonExe -m PyInstaller --noconfirm --clean (Join-Path $PSScriptRoot "Screenly.spec")
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }

    $distExe = Join-Path $PSScriptRoot "dist\Screenly.exe"
    if (-not (Test-Path $distExe)) {
        throw "Build finished without creating $distExe"
    }

    try {
        Copy-Item -Force $distExe $sourceExe -ErrorAction Stop
        Remove-Item -Force $distExe
    } catch {
        Write-Warning "Could not replace $sourceExe (Screenly.exe may be running). Packaging $distExe instead."
        $sourceExe = $distExe
    }
}

if (-not (Test-Path $sourceExe)) {
    throw "$sourceExe not found. Run without -SkipExeBuild first."
}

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
    throw "Inno Setup 6 (ISCC.exe) not found. Install it from https://jrsoftware.org/isinfo.php"
}

Write-Host "[3/3] Compiling Screenly-Setup-$appVersion.exe..." -ForegroundColor Cyan
$issPath = Join-Path $PSScriptRoot "installer\Screenly.iss"
& $iscc "/DAppVersion=$appVersion" "/DSourceExe=$sourceExe" $issPath
if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup compile failed (exit code $LASTEXITCODE)."
}

$setupExe = Join-Path $PSScriptRoot "Screenly-Setup-$appVersion.exe"
if (Test-Path $setupExe) {
    $sizeMB = [math]::Round((Get-Item $setupExe).Length / 1MB, 2)
    Write-Host "Done: $setupExe ($sizeMB MB)" -ForegroundColor Green
} else {
    throw "Expected installer output not found: $setupExe"
}
