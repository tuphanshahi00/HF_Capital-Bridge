param(
    [switch]$GenerateMigrations
)
$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$venvPython = Join-Path $repoRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) {
    throw 'Backend virtual environment is missing. Run scripts\setup-windows.ps1 first.'
}

$previousSettingsModule = $env:DJANGO_SETTINGS_MODULE
$env:DJANGO_SETTINGS_MODULE = 'config.settings.test'
Push-Location (Join-Path $repoRoot 'backend')
try {
    Write-Host 'Using config.settings.test (in-memory SQLite). Neon is not contacted.' -ForegroundColor Cyan
    & $venvPython manage.py check
    if ($LASTEXITCODE -ne 0) { throw 'Django system checks failed.' }

    if ($GenerateMigrations) {
        Write-Host ''
        Write-Host 'Generating missing initial migrations for accounts, campaigns, finance, payments, community, fulfilment and adminops...' -ForegroundColor Yellow
        & $venvPython manage.py makemigrations accounts campaigns finance payments community fulfilment adminops cms --noinput
        if ($LASTEXITCODE -ne 0) { throw 'Migration generation failed.' }
    } else {
        Write-Host ''
        Write-Host 'Previewing pending model migrations (no files will be written)...' -ForegroundColor Cyan
        & $venvPython manage.py makemigrations accounts campaigns finance payments community fulfilment adminops cms --dry-run --verbosity 3 --noinput
        if ($LASTEXITCODE -ne 0) { throw 'Migration preview failed.' }
        Write-Host ''
        Write-Host 'Preview only. Re-run with -GenerateMigrations to write reviewed migration files.' -ForegroundColor Yellow
        return
    }

    Write-Host ''
    Write-Host 'Checking that model state matches committed migration files...' -ForegroundColor Cyan
    & $venvPython manage.py makemigrations --check --dry-run --noinput
    if ($LASTEXITCODE -ne 0) { throw 'Migration consistency check failed. Review generated migrations.' }

    Write-Host ''
    Write-Host 'Running backend tests on isolated in-memory SQLite...' -ForegroundColor Cyan
    & $venvPython manage.py test --settings=config.settings.test
    if ($LASTEXITCODE -ne 0) { throw 'Backend tests failed.' }

    Write-Host ''
    Write-Host 'Migration files generated and backend tests passed.' -ForegroundColor Green
    Write-Host 'Review every generated migration before committing. No Neon connection or schema change occurred.' -ForegroundColor Yellow
    Write-Host ''
    Get-ChildItem -Path 'apps' -Recurse -Filter '*.py' | Where-Object { $_.FullName -match '\\migrations\\' -and $_.Name -ne '__init__.py' } | Select-Object -ExpandProperty FullName
} finally {
    Pop-Location
    if ($null -eq $previousSettingsModule) {
        Remove-Item Env:DJANGO_SETTINGS_MODULE -ErrorAction SilentlyContinue
    } else {
        $env:DJANGO_SETTINGS_MODULE = $previousSettingsModule
    }
}
