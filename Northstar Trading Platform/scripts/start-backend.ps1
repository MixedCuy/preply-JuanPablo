$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location (Join-Path $projectRoot 'backend')
if (-not (Test-Path '.venv\Scripts\Activate.ps1')) {
    throw 'Create backend\.venv and install backend dependencies first. See README.md.'
}
if (-not (Test-Path '.env') -and -not (Test-Path (Join-Path $projectRoot '.env'))) {
    Write-Warning 'No .env found; the API will use safe demo mode and SQLite.'
}
. .\.venv\Scripts\Activate.ps1
alembic upgrade head
uvicorn app.main:app --reload --port 8000
