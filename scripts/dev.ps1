Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$backendPython = Join-Path $projectRoot 'backend\.venv\Scripts\python.exe'
$localEnv = Join-Path $projectRoot '.env.local'
$exampleEnv = Join-Path $projectRoot '.env.example'
$backendLocalEnv = Join-Path $projectRoot 'backend\.env.local'
$backendExampleEnv = Join-Path $projectRoot 'backend\.env.example'
$logDir = Join-Path $projectRoot 'backend\.data'

if (-not (Test-Path -LiteralPath $backendPython)) {
    throw 'Backend virtual environment is missing. Follow README.md installation instructions.'
}
if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
    throw 'npm is missing. Install Node.js first.'
}
if (-not (Test-Path -LiteralPath $localEnv)) {
    Copy-Item -LiteralPath $exampleEnv -Destination $localEnv
}
if (-not (Test-Path -LiteralPath $backendLocalEnv)) {
    Copy-Item -LiteralPath $backendExampleEnv -Destination $backendLocalEnv
}
New-Item -ItemType Directory -Path $logDir -Force | Out-Null

$backendProcess = $null
$runId = [Guid]::NewGuid().ToString('N')
$backendLog = Join-Path $logDir "dev-backend-$runId.err.log"
try {
    # Let the OS allocate the backend port atomically. Read only this process's startup log.
    $backendProcess = Start-Process -FilePath $backendPython -ArgumentList @('-m', 'uvicorn', 'backend.app.main:app', '--host', '127.0.0.1', '--port', '0', '--no-access-log') -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardError $backendLog
    $backendUrl = $null
    for ($attempt = 0; $attempt -lt 240; $attempt++) {
        if ($backendProcess.HasExited) { break }
        try {
            $logText = Get-Content -LiteralPath $backendLog -Raw -ErrorAction Stop
            if ($logText -match 'Uvicorn running on (http://127\.0\.0\.1:\d+)') {
                $candidate = $Matches[1]
                $health = Invoke-RestMethod -Uri "$candidate/health" -TimeoutSec 2
                if ($health.status -eq 'ok') {
                    $backendUrl = $candidate
                    break
                }
            }
        } catch {
            # Startup log may be locked or the server may not be ready yet.
        }
        Start-Sleep -Milliseconds 250
    }
    if (-not $backendUrl -or $backendProcess.HasExited) {
        $details = if (Test-Path -LiteralPath $backendLog) { (Get-Content -LiteralPath $backendLog -Tail 12) -join [Environment]::NewLine } else { 'No backend log was created.' }
        throw "Backend did not start. $details"
    }
    try {
        $status = Invoke-RestMethod -Uri "$backendUrl/health" -TimeoutSec 3
        if ($status.status -ne 'ok') { throw 'Unexpected health response' }
    } catch {
        throw "Backend announced a port but failed its health check. Check $backendLog"
    }

    $env:VITE_API_BASE_URL = $backendUrl
    Write-Host "Backend ready at $backendUrl"
    Write-Host 'Starting frontend. Press Ctrl+C to stop both processes.'
    Push-Location $projectRoot
    try {
        & npm.cmd run dev:frontend -- --host 127.0.0.1
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    } finally {
        Pop-Location
    }
}
finally {
    if ($backendProcess -and -not $backendProcess.HasExited) {
        # Windows venv Python can launch a child interpreter.
        & taskkill.exe /PID $backendProcess.Id /T /F 2>$null | Out-Null
    }
}
