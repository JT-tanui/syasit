# =============================================================================
# Start All Services - PowerShell Script (Windows)
# =============================================================================
# This script starts the entire Assistant system including:
# - Backend Flask API (port 5000)
# - Frontend Next.js (port 3000)
# - External Services: LLM Council, Midscene, CloudMeet, Norish
# =============================================================================

Write-Host "==================================" -ForegroundColor Cyan
Write-Host "  Starting Assistant Services" -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""

# Get the script directory
$SCRIPT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path

# =============================================================================
# 1. Start Backend (Flask API - Port 5000)
# =============================================================================
Write-Host "[1/6] Starting Backend (Flask API on port 5000)..." -ForegroundColor Yellow
Start-Process pwsh -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$SCRIPT_DIR\backend'; python app.py"
) -WindowStyle Normal

Start-Sleep -Seconds 3

# =============================================================================
# 2. Start Frontend (Next.js - Port 3000)
# =============================================================================
Write-Host "[2/6] Starting Frontend (Next.js on port 3000)..." -ForegroundColor Yellow
Start-Process pwsh -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$SCRIPT_DIR\src\web\client'; npm run dev"
) -WindowStyle Normal

Start-Sleep -Seconds 2

# =============================================================================
# 3. Start LLM Council (Port 8000)
# =============================================================================
$councilPath = Join-Path $SCRIPT_DIR "external-services\llm-council"
if (Test-Path $councilPath) {
    Write-Host "[3/6] Starting LLM Council (port 8000)..." -ForegroundColor Yellow
    Start-Process pwsh -ArgumentList @(
        "-NoExit",
        "-Command",
        "cd '$councilPath'; npm start"
    ) -WindowStyle Normal
    Start-Sleep -Seconds 2
} else {
    Write-Host "[3/6] LLM Council not found at $councilPath - Skipping" -ForegroundColor Gray
}

# =============================================================================
# 4. Start Midscene (Port 3001)
# =============================================================================
$midscenePath = Join-Path $SCRIPT_DIR "external-services\midscene"
if (Test-Path $midscenePath) {
    Write-Host "[4/6] Starting Midscene (port 3001)..." -ForegroundColor Yellow
    Start-Process pwsh -ArgumentList @(
        "-NoExit",
        "-Command",
        "cd '$midscenePath'; npm start"
    ) -WindowStyle Normal
    Start-Sleep -Seconds 2
} else {
    Write-Host "[4/6] Midscene not found at $midscenePath - Skipping" -ForegroundColor Gray
}

# =============================================================================
# 5. Start CloudMeet (Port 8787)
# =============================================================================
$cloudmeetPath = Join-Path $SCRIPT_DIR "external-services\cloudmeet"
if (Test-Path $cloudmeetPath) {
    Write-Host "[5/6] Starting CloudMeet (port 8787)..." -ForegroundColor Yellow
    Start-Process pwsh -ArgumentList @(
        "-NoExit",
        "-Command",
        "cd '$cloudmeetPath'; npm run dev"
    ) -WindowStyle Normal
    Start-Sleep -Seconds 2
} else {
    Write-Host "[5/6] CloudMeet not found at $cloudmeetPath - Skipping" -ForegroundColor Gray
}

# =============================================================================
# 6. Start Norish (Port 3002)
# =============================================================================
$norishPath = Join-Path $SCRIPT_DIR "external-services\norish"
if (Test-Path $norishPath) {
    Write-Host "[6/6] Starting Norish (port 3002)..." -ForegroundColor Yellow
    Start-Process pwsh -ArgumentList @(
        "-NoExit",
        "-Command",
        "cd '$norishPath'; npm start"
    ) -WindowStyle Normal
    Start-Sleep -Seconds 2
} else {
    Write-Host "[6/6] Norish not found at $norishPath - Skipping" -ForegroundColor Gray
}

Write-Host ""
Write-Host "==================================" -ForegroundColor Green
Write-Host "  All Services Started!" -ForegroundColor Green
Write-Host "==================================" -ForegroundColor Green
Write-Host ""
Write-Host "Services running at:" -ForegroundColor White
Write-Host "  Backend:     http://localhost:5000" -ForegroundColor Cyan
Write-Host "  Frontend:    http://localhost:3000" -ForegroundColor Cyan
Write-Host "  LLM Council: http://localhost:8000" -ForegroundColor Cyan
Write-Host "  Midscene:    http://localhost:3001" -ForegroundColor Cyan
Write-Host "  CloudMeet:   http://localhost:8787" -ForegroundColor Cyan
Write-Host "  Norish:      http://localhost:3002" -ForegroundColor Cyan
Write-Host ""
Write-Host "To stop all services, run: .\stop-all.ps1" -ForegroundColor Yellow
Write-Host ""
