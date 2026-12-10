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
if (-not (Get-Command bun -ErrorAction SilentlyContinue)) {
    throw 'Bun is missing. Follow README.md installation instructions.'
}
if (-not (Test-Path -LiteralPath $localEnv)) {
    Copy-Item -LiteralPath $exampleEnv -Destination $localEnv
}
if (-not (Test-Path -LiteralPath $backendLocalEnv)) {
    Copy-Item -LiteralPath $backendExampleEnv -Destination $backendLocalEnv
}
New-Item -ItemType Directory -Path $logDir -Force | Out-Null

$portProbe = [System.Net.Sockets.TcpClient]::new()
try {
    $attempt = $portProbe.ConnectAsync('127.0.0.1', 8000)
    if ($attempt.Wait(500) -and $portProbe.Connected) {
        throw 'Port 8000 is already in use. Stop the existing backend before starting a new development session.'
    }
} finally {
    $portProbe.Dispose()
}

$backendProcess = $null
try {
    $backendProcess = Start-Process -FilePath $backendPython -ArgumentList @('-m', 'uvicorn', 'backend.app.main:app', '--host', '127.0.0.1', '--port', '8000') -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logDir 'dev-backend.out.log') -RedirectStandardError (Join-Path $logDir 'dev-backend.err.log')
    $ready = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        Start-Sleep -Milliseconds 250
        if ($backendProcess.HasExited) { break }
        try {
            $status = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health' -TimeoutSec 1
            if ($status.status -eq 'ok') { $ready = $true; break }
        } catch { }
    }
    if (-not $ready -or $backendProcess.HasExited) {
        throw "Backend did not start. Check $logDir\dev-backend.err.log"
    }
    Write-Host 'Backend ready at http://127.0.0.1:8000'
    Write-Host 'Starting frontend. Press Ctrl+C to stop both processes.'
    Push-Location $projectRoot
    try { & bun run dev --host 127.0.0.1 }
    finally { Pop-Location }
}
finally {
    if ($backendProcess -and -not $backendProcess.HasExited) {
        Stop-Process -Id $backendProcess.Id -ErrorAction SilentlyContinue
    }
}
