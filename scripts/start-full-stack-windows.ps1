param(
    [switch]$UseLocalSQLite
)
$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$backendScript = Join-Path $PSScriptRoot 'start-backend-windows.ps1'
$frontendScript = Join-Path $PSScriptRoot 'start-frontend-windows.ps1'

$listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($listener -and $UseLocalSQLite) {
    throw 'Port 8000 is already occupied. Stop the existing backend window first, then rerun with -UseLocalSQLite so the intended local SQLite database is used.'
}

if (-not $listener) {
    Write-Host 'Launching Django API in a separate PowerShell window...' -ForegroundColor Cyan
    $quotedBackendScript = '"' + $backendScript + '"'
    $backendArguments = @('-NoExit', '-ExecutionPolicy', 'Bypass', '-File', $quotedBackendScript)
    if ($UseLocalSQLite) { $backendArguments += '-UseLocalSQLite' }
    Start-Process -FilePath 'powershell.exe' -ArgumentList $backendArguments
} else {
    Write-Host 'Port 8000 already has a listener; checking its health endpoint.' -ForegroundColor Yellow
}

$apiReady = $false
for ($attempt = 1; $attempt -le 30; $attempt++) {
    try {
        $health = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/health/live' -UseBasicParsing -TimeoutSec 2
        if ($health.StatusCode -eq 200) { $apiReady = $true; break }
    } catch {
        Start-Sleep -Seconds 1
    }
}
if (-not $apiReady) {
    throw 'Django did not become healthy at http://127.0.0.1:8000/health/live within 30 seconds. Check the backend PowerShell window before starting Vite.'
}

Write-Host 'Django API is healthy. Starting the Capital Bridge frontend...' -ForegroundColor Green
& $frontendScript
