$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$venvPython = Join-Path $repoRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) {
    throw 'Project virtual environment is missing. Run: powershell -ExecutionPolicy Bypass -File .\scripts\setup-windows.ps1'
}
Push-Location (Join-Path $repoRoot 'backend')
try {
    & $venvPython manage.py runserver 127.0.0.1:8000
    if ($LASTEXITCODE -ne 0) { throw 'Django development server exited with an error.' }
} finally {
    Pop-Location
}
