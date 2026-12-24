$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $ProjectRoot "backend"
$FrontendDir = Join-Path $ProjectRoot "frontend"
$VenvDir = Join-Path $BackendDir ".venv"

function Find-CommandPath([string[]]$Names) {
    foreach ($Name in $Names) {
        $Command = Get-Command $Name -ErrorAction SilentlyContinue
        if ($Command) { return $Command.Source }
    }
    return $null
}

$Python = Find-CommandPath @("py", "python", "python3")
if (-not $Python) {
    throw "Python 3.10+ was not found. Install Python from https://www.python.org/downloads/ and enable 'Add Python to PATH', then run .\setup.ps1 again."
}

$Node = Find-CommandPath @("npm")
if (-not $Node) {
    throw "npm was not found. Install Node.js 18+ from https://nodejs.org/ and run .\setup.ps1 again."
}

if (-not (Test-Path (Join-Path $VenvDir "Scripts\python.exe"))) {
    Write-Host "Creating backend virtual environment..." -ForegroundColor Cyan
    & $Python -m venv $VenvDir
}

$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$VenvPip = Join-Path $VenvDir "Scripts\pip.exe"

Write-Host "Installing backend dependencies..." -ForegroundColor Cyan
& $VenvPython -m pip install --upgrade pip
& $VenvPip install -r (Join-Path $BackendDir "requirements.txt")

if (-not (Test-Path (Join-Path $BackendDir ".env"))) {
    Copy-Item (Join-Path $BackendDir ".env.example") (Join-Path $BackendDir ".env")
    Write-Warning "Created backend\.env. Add your API key before starting the backend."
}

if (-not (Test-Path (Join-Path $FrontendDir ".env"))) {
    Copy-Item (Join-Path $FrontendDir ".env.example") (Join-Path $FrontendDir ".env")
}

$BackendEnv = Join-Path $BackendDir ".env"
$GeminiLine = Get-Content $BackendEnv | Where-Object { $_ -match '^\s*GEMINI_API_KEY\s*=' } | Select-Object -First 1
$NvidiaLine = Get-Content $BackendEnv | Where-Object { $_ -match '^\s*NVIDIA_API_KEY\s*=' } | Select-Object -First 1
$HasGemini = $GeminiLine -and ($GeminiLine -notmatch 'your_gemini_api_key|your_api_key|changeme|^\s*GEMINI_API_KEY\s*=\s*$')
$HasNvidia = $NvidiaLine -and ($NvidiaLine -notmatch 'your_nvidia_api_key|your_api_key|changeme|^\s*NVIDIA_API_KEY\s*=\s*$')
if (-not $HasGemini -and -not $HasNvidia) {
    Write-Warning "Add a real GEMINI_API_KEY and/or NVIDIA_API_KEY to backend\.env before running the backend."
}

Write-Host "Installing frontend dependencies..." -ForegroundColor Cyan
Push-Location $FrontendDir
try { & $Node install } finally { Pop-Location }

Write-Host "Setup complete. Run .\run.ps1 from the project root." -ForegroundColor Green
