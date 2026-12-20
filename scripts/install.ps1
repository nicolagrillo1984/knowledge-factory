#Requires -Version 5.1
<#
  Local install for Windows: creates a venv, installs the package, and
  prepares a .env file. Run from the repository root:

      .\scripts\install.ps1
#>
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

& ".venv\Scripts\python.exe" -m pip install --upgrade pip
& ".venv\Scripts\python.exe" -m pip install -e ".[dev]"

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example — set ANTHROPIC_API_KEY before running kfactory." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Installed. Activate the environment with:" -ForegroundColor Green
Write-Host "  .venv\Scripts\activate"
Write-Host "Then run:"
Write-Host "  kfactory init"
Write-Host "  kfactory serve"
