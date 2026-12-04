# Rebuild GameLens.exe (Windows, CPU-only)
#
#   .\build.ps1                # build onedir + zip
#   .\build.ps1 -SkipTests     # skip pytest
#
param(
    [switch]$SkipTests,
    [switch]$Clean
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    $Python = "python"
}
$env:PYTHONPATH = Join-Path $Root "src"

Write-Host "== GameLens build ==" -ForegroundColor Cyan
Write-Host "Python: $Python"

if (-not $SkipTests) {
    & $Python -m pytest -q
    if ($LASTEXITCODE -ne 0) { throw "Tests failed" }
}

if (-not (Test-Path "src\gamelens\assets\icons\app.ico")) {
    & $Python packaging\make_icon.py
}

if ($Clean -and (Test-Path "dist")) {
    Remove-Item -Recurse -Force "dist"
}
if (Test-Path "build\gamelens") {
    Remove-Item -Recurse -Force "build\gamelens"
}

& $Python -m PyInstaller --noconfirm --clean packaging\gamelens.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

$exe = "dist\GameLens\GameLens.exe"
if (-not (Test-Path $exe)) { throw "Build output missing: $exe" }

$version = (& $Python -c "import gamelens; print(gamelens.__version__)").Trim()
$zip = "dist\GameLens-$version-win64.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path "dist\GameLens\*" -DestinationPath $zip -CompressionLevel Optimal

$size = [math]::Round(((Get-ChildItem "dist\GameLens" -Recurse -File | Measure-Object Length -Sum).Sum / 1MB), 1)
$zipSize = [math]::Round((Get-Item $zip).Length / 1MB, 1)
Write-Host ""
Write-Host "Built: $exe  ($size MB unpacked)" -ForegroundColor Green
Write-Host "Zip:   $zip  ($zipSize MB)" -ForegroundColor Green
