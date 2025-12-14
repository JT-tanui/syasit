# =============================================================================
# Stop All Services - PowerShell Script (Windows)
# =============================================================================
# This script stops all Assistant services gracefully
# =============================================================================

Write-Host "==================================" -ForegroundColor Cyan
Write-Host "  Stopping Assistant Services" -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""

# Get the script directory
$SCRIPT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path

# =============================================================================
# Stop Python processes (Backend)
# =============================================================================
Write-Host "[1/3] Stopping Python Backend..." -ForegroundColor Yellow
$pythonProcesses = Get-Process -Name python -ErrorAction SilentlyContinue | Where-Object {
    $_.Path -like "*Assistant*" -or 
    $_.CommandLine -like "*app.py*" -or
    $_.MainWindowTitle -like "*backend*"
}

if ($pythonProcesses) {
    $pythonProcesses | Stop-Process -Force -ErrorAction SilentlyContinue
    Write-Host "  Stopped $($pythonProcesses.Count) Python process(es)" -ForegroundColor Green
} else {
    Write-Host "  No Python processes found" -ForegroundColor Gray
}

# =============================================================================
# Stop Node.js processes (Frontend + External Services)
# =============================================================================
Write-Host "[2/3] Stopping Node.js services..." -ForegroundColor Yellow
$nodeProcesses = Get-Process -Name node -ErrorAction SilentlyContinue | Where-Object {
    $_.Path -like "*Assistant*" -or
    $_.CommandLine -like "*next*" -or
    $_.CommandLine -like "*npm*" -or
    $_.MainWindowTitle -like "*client*"
}

if ($nodeProcesses) {
    $nodeProcesses | Stop-Process -Force -ErrorAction SilentlyContinue
    Write-Host "  Stopped $($nodeProcesses.Count) Node.js process(es)" -ForegroundColor Green
} else {
    Write-Host "  No Node.js processes found" -ForegroundColor Gray
}

# =============================================================================
# Kill any remaining processes on specific ports
# =============================================================================
Write-Host "[3/3] Checking ports..." -ForegroundColor Yellow
$ports = @(5000, 3000, 8000, 3001, 8787, 3002)

foreach ($port in $ports) {
    $connection = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
    if ($connection) {
        $processId = $connection.OwningProcess
        Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
        Write-Host "  Freed port $port" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "==================================" -ForegroundColor Green
Write-Host "  All Services Stopped!" -ForegroundColor Green
Write-Host "==================================" -ForegroundColor Green
Write-Host ""
