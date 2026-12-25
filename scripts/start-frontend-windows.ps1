$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$frontendDir = Join-Path $repoRoot 'frontend'
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw 'Node.js/npm is not installed. Install the current Node.js LTS release, reopen PowerShell, and run this script again.'
}
Push-Location $frontendDir
try {
    if (-not (Test-Path (Join-Path $frontendDir 'node_modules'))) {
        Write-Host 'Installing frontend dependencies for the first run...' -ForegroundColor Yellow
        npm ci --no-audit --no-fund
        if ($LASTEXITCODE -ne 0) { throw 'npm ci failed.' }
    }
    Write-Host 'Starting Capital Bridge frontend at http://127.0.0.1:5173' -ForegroundColor Green
    npm run dev
    if ($LASTEXITCODE -ne 0) { throw 'Frontend development server exited with an error.' }
} finally {
    Pop-Location
}
