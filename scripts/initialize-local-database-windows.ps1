$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$venvPython = Join-Path $repoRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) {
    throw 'Backend virtual environment is missing. Run scripts\setup-windows.ps1 first.'
}

Write-Host ''
Write-Host 'Capital Bridge - local development database initialization' -ForegroundColor Cyan
Write-Host 'This command uses isolated SQLite only. It will not connect to or modify PostgreSQL/Neon.' -ForegroundColor Yellow

$previousSettings = $env:DJANGO_SETTINGS_MODULE
$previousDatabaseUrl = $env:DATABASE_URL
$previousMigrationUrl = $env:DATABASE_MIGRATION_URL
$previousDjangoEnv = $env:DJANGO_ENV

Push-Location (Join-Path $repoRoot 'backend')
try {
    # Generate missing app migrations using isolated in-memory SQLite settings.
    # No DATABASE_URL from .env can be used while this phase runs.
    $env:DATABASE_URL = ''
    $env:DATABASE_MIGRATION_URL = ''
    $env:DJANGO_SETTINGS_MODULE = 'config.settings.test'
    $env:DJANGO_ENV = 'development'

    Write-Host ''
    Write-Host '[1/4] Checking Django configuration with isolated test settings...' -ForegroundColor Cyan
    & $venvPython manage.py check
    if ($LASTEXITCODE -ne 0) { throw 'Django checks failed. No database migrations were applied.' }

    Write-Host ''
    Write-Host '[2/4] Generating missing application migration files...' -ForegroundColor Cyan
    & $venvPython manage.py makemigrations accounts campaigns finance payments community fulfilment adminops cms --noinput
    if ($LASTEXITCODE -ne 0) { throw 'Migration generation failed. Review the Django error above.' }

    Write-Host ''
    Write-Host '[3/4] Checking migration consistency and running isolated backend tests...' -ForegroundColor Cyan
    & $venvPython manage.py makemigrations --check --dry-run --noinput
    if ($LASTEXITCODE -ne 0) { throw 'Model/migration consistency check failed. Review the generated migration files.' }
    & $venvPython manage.py test --settings=config.settings.test
    if ($LASTEXITCODE -ne 0) { throw 'Backend tests failed. The local development database was not initialized.' }

    # Explicitly select the project's SQLite development fallback for the
    # final schema creation. Empty process variables take precedence over .env.
    $env:DJANGO_SETTINGS_MODULE = 'config.settings.development'
    Write-Host ''
    Write-Host '[4/4] Applying migrations to the local SQLite development database...' -ForegroundColor Cyan
    & $venvPython manage.py migrate --noinput
    if ($LASTEXITCODE -ne 0) { throw 'Local SQLite migration failed. Review the database error above.' }

    Write-Host ''
    Write-Host 'Local development database is ready.' -ForegroundColor Green
    Write-Host "Database file: $(Join-Path $repoRoot 'backend\local-development.sqlite3')" -ForegroundColor Green
    Write-Host 'Generated migration files are source changes. Review and commit them with your code.' -ForegroundColor Yellow
    Write-Host 'Your PostgreSQL/Neon database and its existing data were not modified.' -ForegroundColor Yellow
} finally {
    Pop-Location
    if ($null -eq $previousSettings) { Remove-Item Env:DJANGO_SETTINGS_MODULE -ErrorAction SilentlyContinue } else { $env:DJANGO_SETTINGS_MODULE = $previousSettings }
    if ($null -eq $previousDatabaseUrl) { Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue } else { $env:DATABASE_URL = $previousDatabaseUrl }
    if ($null -eq $previousMigrationUrl) { Remove-Item Env:DATABASE_MIGRATION_URL -ErrorAction SilentlyContinue } else { $env:DATABASE_MIGRATION_URL = $previousMigrationUrl }
    if ($null -eq $previousDjangoEnv) { Remove-Item Env:DJANGO_ENV -ErrorAction SilentlyContinue } else { $env:DJANGO_ENV = $previousDjangoEnv }
}
