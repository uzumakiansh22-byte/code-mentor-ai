$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $ProjectRoot "backend"
$FrontendDir = Join-Path $ProjectRoot "frontend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    throw "Backend is not set up. Run .\setup.ps1 first."
}
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "npm was not found. Install Node.js 18+ and run .\setup.ps1 again."
}
if (-not (Test-Path (Join-Path $BackendDir ".env"))) {
    throw "backend\.env is missing. Run .\setup.ps1 and add the API key."
}

Start-Process powershell.exe -WorkingDirectory $BackendDir -ArgumentList @(
    "-NoExit", "-ExecutionPolicy", "Bypass", "-Command",
    "& '$VenvPython' -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload"
)

Start-Process powershell.exe -WorkingDirectory $FrontendDir -ArgumentList @(
    "-NoExit", "-ExecutionPolicy", "Bypass", "-Command",
    "npm run dev -- --host 127.0.0.1"
)

Start-Sleep -Seconds 2
Start-Process "http://127.0.0.1:5173"
Write-Host "Backend:  http://127.0.0.1:8000/health" -ForegroundColor Green
Write-Host "Frontend: http://127.0.0.1:5173" -ForegroundColor Green
