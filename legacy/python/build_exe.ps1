# Build a single standalone ScrubberDesigner.exe (same pattern as your other tools).
#
# Icon (optional but recommended):
#   assets\icon.ico
#
# Output:
#   dist\ScrubberDesigner.exe

$ErrorActionPreference = "Stop"
$ProjectRoot = $PSScriptRoot
Set-Location $ProjectRoot

# pip/PyInstaller write notices to stderr — don't treat as terminating errors
$prevEap = $ErrorActionPreference
$ErrorActionPreference = "Continue"

Write-Host "Installing build dependencies..."
python -m pip install -r (Join-Path $ProjectRoot "requirements.txt") -q 2>$null
python -m pip install pyinstaller -q 2>$null

$iconPath = Join-Path $ProjectRoot "assets\icon.ico"
if (-not (Test-Path $iconPath)) {
    Write-Warning "assets\icon.ico not found. The EXE will build without a custom icon."
    Write-Warning "Add assets\icon.ico and rebuild to apply your icon."
} else {
    Write-Host "Icon: $iconPath"
}

$env:PYTHONPATH = Join-Path $ProjectRoot "src"

Write-Host "Building ScrubberDesigner.exe (one-file)..."
python -m PyInstaller (Join-Path $ProjectRoot "ScrubberDesigner.spec") --noconfirm --clean
$exit = $LASTEXITCODE
$ErrorActionPreference = $prevEap
if ($exit -ne 0) {
    throw "PyInstaller failed with exit code $exit"
}

$exePath = Join-Path $ProjectRoot "dist\ScrubberDesigner.exe"
if (Test-Path $exePath) {
    $mb = [math]::Round((Get-Item $exePath).Length / 1MB, 1)
    Write-Host ""
    Write-Host "Build complete:"
    Write-Host "  $exePath  ($mb MB)"
    Write-Host ""
    Write-Host "Icon: place/replace assets\icon.ico then re-run this script."
} else {
    throw "Build failed: dist\ScrubberDesigner.exe was not created."
}
