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
    # Select a local port without parsing a potentially locked startup log.
    $port = 8000
    while ($port -lt 8100) {
        $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $port)
        try {
            $listener.Start()
            break
        } catch {
            $port++
        } finally {
            $listener.Stop()
        }
    }
    if ($port -ge 8100) { throw 'No available backend port between 8000 and 8099.' }
    $backendUrl = "http://127.0.0.1:$port"
    $backendProcess = Start-Process -FilePath $backendPython -ArgumentList @('-m', 'uvicorn', 'backend.app.main:app', '--host', '127.0.0.1', '--port', "$port", '--no-access-log') -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardError $backendLog
    $ready = $false
    $deadline = [DateTime]::UtcNow.AddSeconds(60)
    while ([DateTime]::UtcNow -lt $deadline) {
        if ($backendProcess.HasExited) { break }
        try {
            $health = Invoke-RestMethod -Uri "$backendUrl/health" -TimeoutSec 2
            if ($health.status -eq 'ok' -and -not $backendProcess.HasExited) {
                $ready = $true
                break
            }
        } catch {
            # Backend is still starting.
        }
        Start-Sleep -Milliseconds 250
    }
    if (-not $ready) {
        $details = if (Test-Path -LiteralPath $backendLog) { (Get-Content -LiteralPath $backendLog -Tail 12) -join [Environment]::NewLine } else { 'No backend log was created.' }
        throw "Backend health check failed at $backendUrl. $details"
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
