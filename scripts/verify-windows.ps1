$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$venvPython = Join-Path $repoRoot '.venv\Scripts\python.exe'
$frontendDir = Join-Path $repoRoot 'frontend'

if (-not (Test-Path $venvPython)) {
    throw 'Backend environment is missing. First run: powershell -ExecutionPolicy Bypass -File .\scripts\setup-windows.ps1'
}
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw 'Node.js/npm is missing. Install Node.js LTS and reopen PowerShell.'
}

Write-Host ''
Write-Host 'Capital Bridge — backend verification' -ForegroundColor Cyan
& $venvPython -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Python dependency check failed.' }
Push-Location (Join-Path $repoRoot 'backend')
try {
    & $venvPython manage.py check
    if ($LASTEXITCODE -ne 0) { throw 'Django system check failed.' }
    & $venvPython manage.py makemigrations --check --dry-run
    if ($LASTEXITCODE -ne 0) { throw 'Migration consistency check failed.' }
    & $venvPython manage.py test --settings=config.settings.test
    if ($LASTEXITCODE -ne 0) { throw 'Django automated tests failed.' }
} finally { Pop-Location }

Write-Host ''
Write-Host 'Capital Bridge — frontend verification' -ForegroundColor Cyan
Push-Location $frontendDir
try {
    npm ci --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }
    npm run build
    if ($LASTEXITCODE -ne 0) { throw 'Frontend production build failed.' }
} finally { Pop-Location }

Write-Host ''
Write-Host 'All backend and frontend verification steps passed.' -ForegroundColor Green
Write-Host 'Note: these checks do not connect to or migrate Neon.' -ForegroundColor Yellow
