param(
    [switch]$UseLocalSQLite
)
$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$venvPython = Join-Path $repoRoot '.venv\Scripts\python.exe'
$envFile = Join-Path $repoRoot '.env'
$previousDatabaseUrl = $env:DATABASE_URL
$previousMigrationUrl = $env:DATABASE_MIGRATION_URL

Write-Host ''
Write-Host 'Capital Bridge - Django API' -ForegroundColor Cyan

if (-not (Test-Path $venvPython)) {
    throw 'Backend environment is not installed. Run: powershell -ExecutionPolicy Bypass -File .\scripts\setup-windows.ps1'
}
if (-not (Test-Path $envFile)) {
    Copy-Item (Join-Path $repoRoot '.env.example') $envFile
    Write-Host 'Created local .env from .env.example.' -ForegroundColor Yellow
}
& $venvPython (Join-Path $repoRoot 'scripts\initialize_env.py') $envFile
if ($LASTEXITCODE -ne 0) { throw 'Could not initialize the local development secret. Review the setup output.' }

Push-Location (Join-Path $repoRoot 'backend')
try {
    $env:DJANGO_SETTINGS_MODULE = 'config.settings.development'
    $env:DJANGO_ENV = 'development'
    if ($UseLocalSQLite) {
        # Empty process values override .env safely for this process only.
        $env:DATABASE_URL = ''
        $env:DATABASE_MIGRATION_URL = ''
        Write-Host 'Using backend/local-development.sqlite3 (local SQLite only).' -ForegroundColor Yellow
    }
    Write-Host 'Checking Django configuration...' -ForegroundColor Yellow
    & $venvPython manage.py check
    if ($LASTEXITCODE -ne 0) { throw 'Django check failed. Fix the reported configuration error before starting the API.' }

    Write-Host 'Checking whether the configured database schema is ready...' -ForegroundColor Yellow
    & $venvPython manage.py migrate --check
    if ($LASTEXITCODE -ne 0) {
        Write-Host ''
        Write-Host 'Database migrations are pending. The API was not started to avoid registration/login failures.' -ForegroundColor Red
        Write-Host 'For local-only SQLite development, run:' -ForegroundColor Yellow
        Write-Host '  powershell -ExecutionPolicy Bypass -File .\scripts\initialize-local-database-windows.ps1' -ForegroundColor White
        Write-Host 'Then launch local SQLite with: .\scripts\start-full-stack-windows.ps1 -UseLocalSQLite' -ForegroundColor White
        Write-Host 'For PostgreSQL/Neon, first generate and review the migration files, inspect the target and backup, then use the documented gated migration workflow.' -ForegroundColor Yellow
        throw 'Database schema is not ready. No migration was automatically applied.'
    }

    Write-Host ''
    Write-Host 'Starting API at http://127.0.0.1:8000/' -ForegroundColor Green
    Write-Host 'Health endpoint: http://127.0.0.1:8000/health/live' -ForegroundColor Green
    Write-Host 'Keep this terminal open while using the frontend.' -ForegroundColor DarkGray
    & $venvPython manage.py runserver 127.0.0.1:8000
    if ($LASTEXITCODE -ne 0) { throw 'Django development server stopped with an error.' }
} finally {
    Pop-Location
    if ($null -eq $previousDatabaseUrl) { Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue } else { $env:DATABASE_URL = $previousDatabaseUrl }
    if ($null -eq $previousMigrationUrl) { Remove-Item Env:DATABASE_MIGRATION_URL -ErrorAction SilentlyContinue } else { $env:DATABASE_MIGRATION_URL = $previousMigrationUrl }
}
