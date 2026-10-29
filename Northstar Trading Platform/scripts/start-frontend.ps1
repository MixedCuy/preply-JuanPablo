$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location (Join-Path $projectRoot 'frontend')
if (-not (Test-Path 'node_modules')) {
    throw 'Install frontend dependencies with npm install first. See README.md.'
}
npm run dev
