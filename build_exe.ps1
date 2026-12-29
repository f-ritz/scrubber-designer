# Publish a single-file Windows EXE.
# Icon: assets\icon.ico

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
Set-Location $Root

$icon = Join-Path $Root "assets\icon.ico"
if (-not (Test-Path $icon)) {
    Write-Warning "assets\icon.ico not found - EXE will use the default icon."
} else {
    Write-Host "Icon: $icon"
}

Write-Host "Publishing ScrubberDesigner.exe single-file self-contained..."
dotnet publish (Join-Path $Root "src\ScrubberDesigner.App\ScrubberDesigner.App.csproj") `
    -p:Version=$((Get-Content VERSION -Raw).Trim()) `
    -c Release `
    -r win-x64 `
    --self-contained true `
    -p:PublishSingleFile=true `
    -p:IncludeNativeLibrariesForSelfExtract=true `
    -p:EnableCompressionInSingleFile=true `
    -p:DebugType=None `
    -p:DebugSymbols=false `
    -o (Join-Path $Root "dist")

$exe = Join-Path $Root "dist\ScrubberDesigner.exe"
if (Test-Path $exe) {
    $mb = [math]::Round((Get-Item $exe).Length / 1MB, 1)
    Write-Host ""
    Write-Host "Build complete:"
    Write-Host "  $exe"
    Write-Host "  Size: $mb MB"
} else {
    throw "Publish failed: dist\ScrubberDesigner.exe not found."
}

