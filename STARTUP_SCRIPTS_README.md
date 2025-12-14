# Startup & Shutdown Scripts

Automated scripts to start and stop all Assistant services with one command.

## 📦 Services Managed

These scripts manage the following services:

1. **Backend API** (Flask) - Port 5000
2. **Frontend UI** (Next.js) - Port 3000
3. **LLM Council** (External) - Port 8000
4. **Midscene** (External) - Port 3001
5. **CloudMeet** (External) - Port 8787
6. **Norish** (External) - Port 3002

## 🪟 Windows (PowerShell)

### Start All Services
```powershell
.\start-all.ps1
```

### Stop All Services
```powershell
.\stop-all.ps1
```

### First Time Setup
You may need to enable script execution:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

## 🐧 Linux / 🍎 macOS (Bash)

### Start All Services
```bash
chmod +x start-all.sh stop-all.sh  # Make executable (first time only)
./start-all.sh
```

### Stop All Services
```bash
./stop-all.sh
```

## ✨ Features

### Smart Service Detection
- Automatically detects which external services are installed
- Skips services that aren't found (won't fail)
- Opens each service in a separate terminal window

### Multi-Platform Support
- **Windows**: Uses PowerShell with separate windows
- **Linux**: Uses `gnome-terminal` or `xterm`
- **macOS**: Uses native Terminal.app via AppleScript

### Graceful Shutdown
- Sends SIGTERM first (graceful shutdown)
- Waits 2 seconds for processes to exit
- Force kills with SIGKILL if needed
- Frees up all ports

## 📂 Directory Structure Expected

```
j:\Assistant\
├── backend\
│   └── app.py              # Flask backend
├── src\web\client\
│   ├── package.json        # Next.js frontend
│   └── ...
└── external-services\      # Optional external services
    ├── llm-council\
    ├── midscene\
    ├── cloudmeet\
    └── norish\
```

## 🔧 Customization

### Changing Ports
Edit the port numbers in the script files if your services run on different ports.

**PowerShell** (`start-all.ps1`, `stop-all.ps1`):
```powershell
$ports = @(5000, 3000, 8000, 3001, 8787, 3002)
```

**Bash** (`start-all.sh`, `stop-all.sh`):
```bash
PORTS=(5000 3000 8000 3001 8787 3002)
```

### Adding New Services
Add a new section following the existing pattern:

```powershell
# PowerShell
$servicePath = Join-Path $SCRIPT_DIR "external-services\my-service"
if (Test-Path $servicePath) {
    Write-Host "[X/Y] Starting My Service (port 9000)..." -ForegroundColor Yellow
    Start-Process pwsh -ArgumentList @(
        "-NoExit",
        "-Command",
        "cd '$servicePath'; npm start"
    ) -WindowStyle Normal
    Start-Sleep -Seconds 2
}
```

```bash
# Bash
SERVICE_PATH="$SCRIPT_DIR/external-services/my-service"
if [ -d "$SERVICE_PATH" ]; then
    echo "[X/Y] Starting My Service (port 9000)..."
    gnome-terminal -- bash -c "cd '$SERVICE_PATH' && npm start; exec bash"
    sleep 2
fi
```

## 🐛 Troubleshooting

### "Port already in use"
Run the stop script first:
```powershell
.\stop-all.ps1  # Windows
./stop-all.sh   # Linux/Mac
```

### "Permission denied" (Linux/Mac)
Make scripts executable:
```bash
chmod +x *.sh
```

### "Cannot run scripts" (Windows)
Enable PowerShell script execution:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Services not starting in separate windows
**Linux**: Install `gnome-terminal` or `xterm`:
```bash
sudo apt install gnome-terminal  # Ubuntu/Debian
sudo dnf install gnome-terminal  # Fedora
```

**macOS**: Terminal.app is built-in, should work automatically

## 📝 Logs

Each service opens in its own terminal window, so you can see real-time logs for:
- Debugging errors
- Monitoring requests
- Checking startup messages

## ⚡ Quick Reference

| Platform | Start Command | Stop Command |
|----------|---------------|--------------|
| Windows  | `.\start-all.ps1` | `.\stop-all.ps1` |
| Linux    | `./start-all.sh` | `./stop-all.sh` |
| macOS    | `./start-all.sh` | `./stop-all.sh` |

---

**Happy coding! 🚀**
