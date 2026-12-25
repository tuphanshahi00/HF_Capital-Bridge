param(
    [switch]$ApplyMigrations
)
$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$venvPython = Join-Path $repoRoot '.venv\Scripts\python.exe'
$envFile = Join-Path $repoRoot '.env'
if (-not (Test-Path $venvPython)) { throw 'Run scripts\setup-windows.ps1 first.' }
if (-not (Test-Path $envFile)) { throw 'Repository-root .env is missing. Run scripts\setup-windows.ps1 first.' }

function Read-DotEnvFile([string]$Path) {
    $values = @{}
    foreach ($line in Get-Content -LiteralPath $Path) {
        if ($line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$') {
            $name = $Matches[1]
            $value = $Matches[2].Trim()
            if ($value.Length -ge 2) {
                $first = $value.Substring(0, 1)
                $last = $value.Substring($value.Length - 1, 1)
                if (($first -eq '"' -and $last -eq '"') -or ($first -eq "'" -and $last -eq "'")) {
                    $value = $value.Substring(1, $value.Length - 2)
                }
            }
            $values[$name] = $value
        }
    }
    return $values
}

function Assert-RealPostgresUrl([string]$Value, [string]$Name) {
    if ([string]::IsNullOrWhiteSpace($Value)) { throw "$Name is empty in .env." }
    if ($Value -match '(?i)(replace|paste_the_exact|example\.com|your[_-])') {
        throw "$Name still contains a placeholder. Copy the exact Neon Console URL locally."
    }
    $parsed = $null
    if (-not [Uri]::TryCreate($Value, [UriKind]::Absolute, [ref]$parsed)) {
        throw "$Name is not a valid absolute database URL."
    }
    if ($parsed.Scheme -notin @('postgres', 'postgresql')) {
        throw "$Name must use a PostgreSQL URL."
    }
    if ([string]::IsNullOrWhiteSpace($parsed.Host) -or [string]::IsNullOrWhiteSpace($parsed.AbsolutePath.Trim('/'))) {
        throw "$Name must include a database host and database name."
    }
    return $parsed
}

$values = Read-DotEnvFile $envFile
$runtimeUrl = [string]$values['DATABASE_URL']
$migrationUrl = [string]$values['DATABASE_MIGRATION_URL']
$mode = if ($values.ContainsKey('NEON_CONNECTION_MODE')) { [string]$values['NEON_CONNECTION_MODE'] } else { 'pooled' }
$mode = $mode.Trim().ToLowerInvariant()
if ($mode -notin @('direct', 'pooled')) { throw 'NEON_CONNECTION_MODE must be direct or pooled.' }

$runtimeUri = Assert-RealPostgresUrl $runtimeUrl 'DATABASE_URL'
if ($mode -eq 'pooled' -and $runtimeUri.Host -notmatch '-pooler\.') {
    throw 'DATABASE_URL must be the Neon pooled URL (hostname contains -pooler) when NEON_CONNECTION_MODE=pooled.'
}
if ($mode -eq 'direct' -and $runtimeUri.Host -match '-pooler\.') {
    throw 'DATABASE_URL must be a direct (non-pooler) URL when NEON_CONNECTION_MODE=direct.'
}

if ($mode -eq 'pooled' -or -not [string]::IsNullOrWhiteSpace($migrationUrl)) {
    $migrationUri = Assert-RealPostgresUrl $migrationUrl 'DATABASE_MIGRATION_URL'
    if ($migrationUri.Host -match '-pooler\.') {
        throw 'DATABASE_MIGRATION_URL must use the direct Neon endpoint (no -pooler hostname).'
    }
    $runtimeHost = $runtimeUri.Host -replace '-pooler(?=\.)', ''
    if ($runtimeHost -ne $migrationUri.Host) {
        throw 'Runtime and migration URLs do not point to the same Neon project/branch host.'
    }
    if ($runtimeUri.AbsolutePath.Trim('/') -ne $migrationUri.AbsolutePath.Trim('/')) {
        throw 'Runtime and migration URLs must use the same database name.'
    }
}

$targetEnvironment = [string]$values['NEON_TARGET_ENV']
$targetBranch = [string]$values['NEON_TARGET_BRANCH']
$backupConfirmed = ([string]$values['NEON_BACKUP_CONFIRMED']).Trim().ToLowerInvariant() -eq 'true'
if ($targetEnvironment -and $targetEnvironment.Trim().ToLowerInvariant() -ne 'development') {
    if ($ApplyMigrations) { throw 'Migration apply is blocked: NEON_TARGET_ENV must be development.' }
    Write-Warning 'NEON_TARGET_ENV is not development. This script will only perform connection/plan checks.'
}

Push-Location (Join-Path $repoRoot 'backend')
try {
    Write-Host 'Checking app runtime database connection...' -ForegroundColor Cyan
    & $venvPython manage.py check_database_connection --database default
    if ($LASTEXITCODE -ne 0) { throw 'Neon runtime database connection check failed. No migrations were applied.' }

    Write-Host ''
    Write-Host 'Checking direct migration database connection...' -ForegroundColor Cyan
    & $venvPython manage.py check_database_connection --database migrations
    if ($LASTEXITCODE -ne 0) { throw 'Neon direct migration connection check failed. No migrations were applied.' }

    Write-Host ''
    Write-Host 'Checking Django configuration against the runtime database...' -ForegroundColor Cyan
    & $venvPython manage.py check --database default
    if ($LASTEXITCODE -ne 0) { throw 'Django database system check failed.' }

    Write-Host ''
    Write-Host 'Migration plan (direct endpoint):' -ForegroundColor Cyan
    & $venvPython manage.py migrate --plan --database migrations
    if ($LASTEXITCODE -ne 0) { throw 'Could not build the migration plan.' }

    if ($ApplyMigrations) {
        if (-not $targetEnvironment -or $targetEnvironment.Trim().ToLowerInvariant() -ne 'development') {
            throw 'Set NEON_TARGET_ENV=development in .env before applying migrations.'
        }
        if (-not $targetBranch -or $targetBranch -match '(?i)prod|production') {
            throw 'Set NEON_TARGET_BRANCH to the exact non-production development branch name from Neon Console.'
        }
        if (-not $backupConfirmed) {
            throw 'Set NEON_BACKUP_CONFIRMED=true only after verifying a Neon restore point/branch backup.'
        }
        Write-Host ''
        Write-Host "Target label: $targetEnvironment / $targetBranch" -ForegroundColor Yellow
        Write-Warning 'Check the Neon Console now. Confirm the selected project, branch, database and role are the intended DEVELOPMENT target.'
        $typed = Read-Host 'Type APPLY DEVELOPMENT MIGRATIONS to continue'
        if ($typed -cne 'APPLY DEVELOPMENT MIGRATIONS') {
            throw 'Confirmation did not match. No migrations were applied.'
        }
        Write-Host ''
        Write-Host 'Applying migrations to the confirmed Neon development branch...' -ForegroundColor Yellow
        & $venvPython manage.py migrate --database migrations --noinput
        if ($LASTEXITCODE -ne 0) { throw 'Neon migration failed. Inspect the migration state before retrying.' }
        Write-Host 'Post-migration plan (should show no pending operations):' -ForegroundColor Cyan
        & $venvPython manage.py migrate --plan --database migrations
        if ($LASTEXITCODE -ne 0) { throw 'Could not verify post-migration state.' }
        Write-Host 'Migrations applied and post-migration plan generated.' -ForegroundColor Green
    } else {
        Write-Host ''
        Write-Host 'Both connections verified. No schema changes were applied.' -ForegroundColor Green
        Write-Host 'Review the migration plan before using -ApplyMigrations.'
    }
} finally {
    Pop-Location
}
