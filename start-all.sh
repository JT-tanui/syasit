#!/bin/bash
# =============================================================================
# Start All Services - Bash Script (Linux/Mac)
# =============================================================================
# This script starts the entire Assistant system including:
# - Backend Flask API (port 5000)
# - Frontend Next.js (port 3000)
# - External Services: LLM Council, Midscene, CloudMeet, Norish
# =============================================================================

echo "=================================="
echo "  Starting Assistant Services"
echo "=================================="
echo ""

# Get the script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# =============================================================================
# 1. Start Backend (Flask API - Port 5000)
# =============================================================================
echo "[1/6] Starting Backend (Flask API on port 5000)..."
if command -v gnome-terminal &> /dev/null; then
    gnome-terminal -- bash -c "cd '$SCRIPT_DIR/backend' && python app.py; exec bash"
elif command -v xterm &> /dev/null; then
    xterm -e "cd '$SCRIPT_DIR/backend' && python app.py" &
elif [[ "$OSTYPE" == "darwin"* ]]; then
    osascript -e "tell app \"Terminal\" to do script \"cd '$SCRIPT_DIR/backend' && python app.py\""
else
    cd "$SCRIPT_DIR/backend" && python app.py &
fi

sleep 3

# =============================================================================
# 2. Start Frontend (Next.js - Port 3000)
# =============================================================================
echo "[2/6] Starting Frontend (Next.js on port 3000)..."
FRONTEND_PATH="$SCRIPT_DIR/frontend"
if command -v gnome-terminal &> /dev/null; then
    gnome-terminal -- bash -c "cd '$FRONTEND_PATH' && npm run dev; exec bash"
elif command -v xterm &> /dev/null; then
    xterm -e "cd '$FRONTEND_PATH' && npm run dev" &
elif [[ "$OSTYPE" == "darwin"* ]]; then
    osascript -e "tell app \"Terminal\" to do script \"cd '$FRONTEND_PATH' && npm run dev\""
else
    cd "$FRONTEND_PATH" && npm run dev &
fi

sleep 2

# =============================================================================
# 3. Start LLM Council (Port 8000)
# =============================================================================
COUNCIL_PATH="$SCRIPT_DIR/external-services/llm-council"
if [ -d "$COUNCIL_PATH" ]; then
    echo "[3/6] Starting LLM Council (port 8000)..."
    if command -v gnome-terminal &> /dev/null; then
        gnome-terminal -- bash -c "cd '$COUNCIL_PATH' && npm start; exec bash"
    elif command -v xterm &> /dev/null; then
        xterm -e "cd '$COUNCIL_PATH' && npm start" &
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        osascript -e "tell app \"Terminal\" to do script \"cd '$COUNCIL_PATH' && npm start\""
    else
        cd "$COUNCIL_PATH" && npm start &
    fi
    sleep 2
else
    echo "[3/6] LLM Council not found at $COUNCIL_PATH - Skipping"
fi

# =============================================================================
# 4. Start Midscene (Port 3001)
# =============================================================================
MIDSCENE_PATH="$SCRIPT_DIR/external-services/midscene"
if [ -d "$MIDSCENE_PATH" ]; then
    echo "[4/6] Starting Midscene (port 3001)..."
    if command -v gnome-terminal &> /dev/null; then
        gnome-terminal -- bash -c "cd '$MIDSCENE_PATH' && npm start; exec bash"
    elif command -v xterm &> /dev/null; then
        xterm -e "cd '$MIDSCENE_PATH' && npm start" &
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        osascript -e "tell app \"Terminal\" to do script \"cd '$MIDSCENE_PATH' && npm start\""
    else
        cd "$MIDSCENE_PATH" && npm start &
    fi
    sleep 2
else
    echo "[4/6] Midscene not found at $MIDSCENE_PATH - Skipping"
fi

# =============================================================================
# 5. Start CloudMeet (Port 8787)
# =============================================================================
CLOUDMEET_PATH="$SCRIPT_DIR/external-services/cloudmeet"
if [ -d "$CLOUDMEET_PATH" ]; then
    echo "[5/6] Starting CloudMeet (port 8787)..."
    if command -v gnome-terminal &> /dev/null; then
        gnome-terminal -- bash -c "cd '$CLOUDMEET_PATH' && npm run dev; exec bash"
    elif command -v xterm &> /dev/null; then
        xterm -e "cd '$CLOUDMEET_PATH' && npm run dev" &
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        osascript -e "tell app \"Terminal\" to do script \"cd '$CLOUDMEET_PATH' && npm run dev\""
    else
        cd "$CLOUDMEET_PATH" && npm run dev &
    fi
    sleep 2
else
    echo "[5/6] CloudMeet not found at $CLOUDMEET_PATH - Skipping"
fi

# =============================================================================
# 6. Start Norish (Port 3002)
# =============================================================================
NORISH_PATH="$SCRIPT_DIR/external-services/norish"
if [ -d "$NORISH_PATH" ]; then
    echo "[6/6] Starting Norish (port 3002)..."
    if command -v gnome-terminal &> /dev/null; then
        gnome-terminal -- bash -c "cd '$NORISH_PATH' && npm start; exec bash"
    elif command -v xterm &> /dev/null; then
        xterm -e "cd '$NORISH_PATH' && npm start" &
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        osascript -e "tell app \"Terminal\" to do script \"cd '$NORISH_PATH' && npm start\""
    else
        cd "$NORISH_PATH" && npm start &
    fi
    sleep 2
else
    echo "[6/6] Norish not found at $NORISH_PATH - Skipping"
fi

echo ""
echo "=================================="
echo "  All Services Started!"
echo "=================================="
echo ""
echo "Services running at:"
echo "  Backend:     http://localhost:5000"
echo "  Frontend:    http://localhost:3000"
echo "  LLM Council: http://localhost:8000"
echo "  Midscene:    http://localhost:3001"
echo "  CloudMeet:   http://localhost:8787"
echo "  Norish:      http://localhost:3002"
echo ""
echo "To stop all services, run: ./stop-all.sh"
echo ""
