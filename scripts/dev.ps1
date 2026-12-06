# Start sidecar + Vite UI for local development.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    python -m venv .venv
    .\.venv\Scripts\pip.exe install -e ".[dev]"
}

Start-Process -FilePath ".\.venv\Scripts\python.exe" -ArgumentList "-m","sidecar.main" -WorkingDirectory $Root
Set-Location "$Root\apps\desktop"
if (-not (Test-Path "node_modules")) { npm install }
npm run dev
