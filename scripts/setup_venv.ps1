$ErrorActionPreference = "Stop"

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

& ".venv\Scripts\Activate.ps1"

python -m pip install --upgrade pip
pip install -r requirements/dev.txt

if ((Test-Path ".env.example") -and -not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example - update it with real values."
}

Write-Host "Virtual environment ready. Activate with: .venv\Scripts\Activate.ps1"
