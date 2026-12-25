$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$venvPython = Join-Path $repoRoot '.venv\Scripts\python.exe'
$requirements = Join-Path $repoRoot 'backend\requirements.txt'

Write-Host ''
Write-Host 'Capital Bridge - Windows environment setup' -ForegroundColor Cyan
Write-Host "Project: $repoRoot"

if (-not (Test-Path $venvPython)) {
    $pyLauncher = Get-Command 'py' -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        $pythonVersion = & py -3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
        if ($LASTEXITCODE -ne 0) { throw 'Python launcher could not find a Python 3 installation.' }
        Write-Host "Using Python $pythonVersion"
        & py -3 -m venv (Join-Path $repoRoot '.venv')
    } else {
        $pythonCommand = Get-Command 'python' -ErrorAction SilentlyContinue
        if (-not $pythonCommand) { throw 'Python was not found. Install Python 3.12-3.15 and retry.' }
        $pythonVersion = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
        if ($LASTEXITCODE -ne 0) { throw 'Could not run Python.' }
        Write-Host "Using Python $pythonVersion"
        & python -m venv (Join-Path $repoRoot '.venv')
    }
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the .venv virtual environment.' }
}

if (-not (Test-Path $venvPython)) { throw 'Virtual environment Python was not created.' }
$versionText = & $venvPython -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ($LASTEXITCODE -ne 0) { throw 'Could not inspect virtual environment Python.' }
$versionParts = $versionText.Trim().Split('.')
$major = [int]$versionParts[0]
$minor = [int]$versionParts[1]
if ($major -ne 3 -or $minor -lt 12 -or $minor -gt 15) {
    throw "Python $versionText is not supported by this project's Django 6.1 baseline. Use Python 3.12, 3.13, 3.14, or 3.15."
}

Write-Host ''
Write-Host 'Upgrading pip...' -ForegroundColor Yellow
& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'pip upgrade failed. Check your internet connection and retry.' }

Write-Host ''
Write-Host 'Installing Capital Bridge backend dependencies...' -ForegroundColor Yellow
& $venvPython -m pip install -r $requirements
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed. Review the pip error above, then rerun this script.' }

$envFile = Join-Path $repoRoot '.env'
if (-not (Test-Path $envFile)) {
    Copy-Item (Join-Path $repoRoot '.env.example') $envFile
    Write-Host 'Created repository-root .env from .env.example.'
}
& $venvPython (Join-Path $repoRoot 'scripts\initialize_env.py') $envFile
if ($LASTEXITCODE -ne 0) { throw 'Could not initialize local environment settings.' }

Write-Host ''
Write-Host 'Checking Django installation...' -ForegroundColor Yellow
& $venvPython -c "import django, rest_framework; print('Django', django.get_version()); print('Django REST Framework', rest_framework.VERSION)"
if ($LASTEXITCODE -ne 0) { throw 'Django imports failed after installation.' }

$previousSettingsModule = $env:DJANGO_SETTINGS_MODULE
$env:DJANGO_SETTINGS_MODULE = 'config.settings.test'
Push-Location (Join-Path $repoRoot 'backend')
try {
    Write-Host ''
    Write-Host 'Running Django system checks...' -ForegroundColor Yellow
    & $venvPython manage.py check
    if ($LASTEXITCODE -ne 0) { throw 'Django system check failed.' }

    Write-Host ''
    Write-Host 'Generating application migrations if needed...' -ForegroundColor Yellow
    & $venvPython manage.py makemigrations accounts campaigns finance payments community fulfilment adminops cms --noinput
    if ($LASTEXITCODE -ne 0) { throw 'Campaign, finance, payments, community and fulfilment migration generation failed.' }

    Write-Host ''
    Write-Host 'Checking model/migration consistency...' -ForegroundColor Yellow
    & $venvPython manage.py makemigrations --check --dry-run
    if ($LASTEXITCODE -ne 0) { throw 'Model/migration consistency check failed.' }

    Write-Host ''
    Write-Host 'Running isolated tests (SQLite in-memory; this does not touch Neon)...' -ForegroundColor Yellow
    & $venvPython manage.py test --settings=config.settings.test
    if ($LASTEXITCODE -ne 0) { throw 'Automated tests failed.' }
} finally {
    Pop-Location
    if ($null -eq $previousSettingsModule) {
        Remove-Item Env:DJANGO_SETTINGS_MODULE -ErrorAction SilentlyContinue
    } else {
        $env:DJANGO_SETTINGS_MODULE = $previousSettingsModule
    }
}

Write-Host ''
Write-Host 'Setup completed successfully.' -ForegroundColor Green
Write-Host 'Use .\.venv\Scripts\python.exe for all project commands.'
Write-Host 'Next: keep the pooled URL in DATABASE_URL; add the direct (non-pooler) URL to DATABASE_MIGRATION_URL before checking or applying Neon migrations.'
