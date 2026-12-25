# Applies the migrations that already exist in the repo to the LOCAL SQLite development database.
# Fast (no test run). Never touches PostgreSQL/Neon: DATABASE_URL is cleared for this process only.
$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$py = Join-Path $repoRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) { throw 'Virtual environment missing. Run scripts\setup-windows.ps1 first.' }
$prev = @{ s = $env:DJANGO_SETTINGS_MODULE; d = $env:DATABASE_URL; m = $env:DATABASE_MIGRATION_URL }
Push-Location (Join-Path $repoRoot 'backend')
try {
    $env:DJANGO_SETTINGS_MODULE = 'config.settings.development'
    $env:DATABASE_URL = ''; $env:DATABASE_MIGRATION_URL = ''
    & $py manage.py migrate --noinput
    if ($LASTEXITCODE -ne 0) { throw 'migrate failed. Read the error above.' }
    & $py manage.py doctor
    Write-Host 'Local SQLite database is up to date. Start with: .\scripts\start-full-stack-windows.ps1 -UseLocalSQLite' -ForegroundColor Green
} finally {
    Pop-Location
    foreach ($p in @(@('DJANGO_SETTINGS_MODULE','s'), @('DATABASE_URL','d'), @('DATABASE_MIGRATION_URL','m'))) {
        if ($null -eq $prev[$p[1]]) { Remove-Item "Env:$($p[0])" -ErrorAction SilentlyContinue } else { Set-Item "Env:$($p[0])" $prev[$p[1]] }
    }
}
