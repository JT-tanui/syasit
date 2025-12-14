#!/bin/bash
# =============================================================================
# Stop All Services - Bash Script (Linux/Mac)
# =============================================================================
# This script stops all Assistant services gracefully
# =============================================================================

echo "=================================="
echo "  Stopping Assistant Services"
echo "=================================="
echo ""

# Get the script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# =============================================================================
# Stop Python processes (Backend)
# =============================================================================
echo "[1/3] Stopping Python Backend..."
PYTHON_PIDS=$(pgrep -f "python.*app.py|python.*Assistant/backend")
if [ -n "$PYTHON_PIDS" ]; then
    echo "$PYTHON_PIDS" | xargs kill -15 2>/dev/null
    sleep 2
    # Force kill if still running
    PYTHON_PIDS=$(pgrep -f "python.*app.py|python.*Assistant/backend")
    if [ -n "$PYTHON_PIDS" ]; then
        echo "$PYTHON_PIDS" | xargs kill -9 2>/dev/null
    fi
    echo "  Stopped Python process(es)"
else
    echo "  No Python processes found"
fi

# =============================================================================
# Stop Node.js processes (Frontend + External Services)
# =============================================================================
echo "[2/3] Stopping Node.js services..."
NODE_PIDS=$(pgrep -f "node.*next|npm.*dev|node.*Assistant")
if [ -n "$NODE_PIDS" ]; then
    echo "$NODE_PIDS" | xargs kill -15 2>/dev/null
    sleep 2
    # Force kill if still running
    NODE_PIDS=$(pgrep -f "node.*next|npm.*dev|node.*Assistant")
    if [ -n "$NODE_PIDS" ]; then
        echo "$NODE_PIDS" | xargs kill -9 2>/dev/null
    fi
    echo "  Stopped Node.js process(es)"
else
    echo "  No Node.js processes found"
fi

# =============================================================================
# Kill any remaining processes on specific ports
# =============================================================================
echo "[3/3] Checking ports..."
PORTS=(5000 3000 8000 3001 8787 3002)

for PORT in "${PORTS[@]}"; do
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        PID=$(lsof -ti:$PORT 2>/dev/null)
    else
        # Linux
        PID=$(fuser $PORT/tcp 2>/dev/null | awk '{print $1}')
    fi
    
    if [ -n "$PID" ]; then
        kill -15 $PID 2>/dev/null
        sleep 1
        # Force kill if still running
        if kill -0 $PID 2>/dev/null; then
            kill -9 $PID 2>/dev/null
        fi
        echo "  Freed port $PORT"
    fi
done

echo ""
echo "=================================="
echo "  All Services Stopped!"
echo "=================================="
echo ""
