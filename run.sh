#!/usr/bin/env bash
# WeatherOps Platform — Local Development Runner
# Starts all services that can run without external infrastructure (PostgreSQL/Redis)

set -e

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV="$ROOT_DIR/.venv37"
PYTHON="$VENV/bin/python"
export PYTHONPATH="$ROOT_DIR/shared_lib"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

PIDS=()

cleanup() {
    echo ""
    echo -e "${YELLOW}Shutting down services...${NC}"
    for pid in "${PIDS[@]}"; do
        kill "$pid" 2>/dev/null && echo "  Stopped PID $pid"
    done
    wait 2>/dev/null
    echo -e "${GREEN}All services stopped.${NC}"
    exit 0
}

trap cleanup SIGINT SIGTERM

# --- Preflight checks ---
if [ ! -d "$VENV" ]; then
    echo -e "${RED}Python 3.7 venv not found at $VENV${NC}"
    echo "Run: make setup-py37"
    exit 1
fi

echo -e "${CYAN}======================================${NC}"
echo -e "${CYAN}  WeatherOps Platform — Local Runner  ${NC}"
echo -e "${CYAN}======================================${NC}"
echo ""
$PYTHON --version
echo ""

# --- Start Forecast Engine (port 8001) ---
echo -e "${GREEN}[1/2] Starting Forecast Engine on :8001 ...${NC}"
$VENV/bin/uvicorn forecast_engine.app:app --host 0.0.0.0 --port 8001 --log-level warning &
PIDS+=($!)
sleep 2

# --- Start API Gateway (port 8000) ---
echo -e "${GREEN}[2/2] Starting API Gateway on :8000 ...${NC}"
$PYTHON -c "
import os, sys
os.environ['API_PORT'] = '8000'
from api_gateway.app import app
app.run(host='0.0.0.0', port=8000, debug=False, use_reloader=False)
" &
PIDS+=($!)
sleep 2

# --- Verify services are up ---
echo ""
echo -e "${CYAN}--- Health Checks ---${NC}"

GW_OK=false
FE_OK=false

if curl -sf http://localhost:8001/health > /dev/null 2>&1; then
    echo -e "  Forecast Engine :8001  ${GREEN}UP${NC}"
    FE_OK=true
else
    echo -e "  Forecast Engine :8001  ${RED}DOWN${NC}"
fi

if curl -sf http://localhost:8000/api/v1/health > /dev/null 2>&1; then
    echo -e "  API Gateway     :8000  ${GREEN}UP${NC}"
    GW_OK=true
else
    echo -e "  API Gateway     :8000  ${RED}DOWN${NC}"
fi

echo ""

if [ "$GW_OK" = false ] || [ "$FE_OK" = false ]; then
    echo -e "${RED}Some services failed to start. Check the output above.${NC}"
    cleanup
fi

# --- Demo requests ---
echo -e "${CYAN}--- Running Demo ---${NC}"
echo ""

# Login
echo -e "${YELLOW}1) POST /api/v1/auth/login${NC}"
LOGIN_RESP=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
    -H "Content-Type: application/json" \
    -d '{"email": "demo@weatherops.com", "password": "demo123"}')
echo "$LOGIN_RESP" | python3 -m json.tool
TOKEN=$(echo "$LOGIN_RESP" | python3 -c "import sys,json; print(json.load(sys.stdin)['token'])")
echo ""

# Forecast
echo -e "${YELLOW}2) POST /api/v1/weather/forecast (Tel Aviv, 48h)${NC}"
curl -s -X POST http://localhost:8000/api/v1/weather/forecast \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $TOKEN" \
    -d '{"location": {"latitude": 32.08, "longitude": 34.78, "city": "Tel Aviv"}, "hours_ahead": 48}' \
    | python3 -m json.tool
echo ""

# Batch forecast
echo -e "${YELLOW}3) POST /api/v1/weather/forecast/batch (3 cities)${NC}"
curl -s -X POST http://localhost:8000/api/v1/weather/forecast/batch \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $TOKEN" \
    -d '{
        "locations": [
            {"latitude": 32.08, "longitude": 34.78, "city": "Tel Aviv"},
            {"latitude": 40.71, "longitude": -74.01, "city": "New York"},
            {"latitude": 51.51, "longitude": -0.13, "city": "London"}
        ],
        "hours_ahead": 24
    }' | python3 -m json.tool
echo ""

# Model stats
echo -e "${YELLOW}4) GET /forecast/model/stats${NC}"
curl -s http://localhost:8001/model/stats | python3 -m json.tool
echo ""

# Health
echo -e "${YELLOW}5) GET /api/v1/health${NC}"
curl -s http://localhost:8000/api/v1/health | python3 -m json.tool
echo ""

echo -e "${CYAN}======================================${NC}"
echo -e "${GREEN}  Services running. Press Ctrl+C to stop.${NC}"
echo -e "${CYAN}======================================${NC}"
echo ""
echo "  Dashboard:       http://localhost:8000/app"
echo "  API Gateway:     http://localhost:8000/api/v1/health"
echo "  Forecast Engine: http://localhost:8001/docs  (Swagger UI)"
echo ""

# Open browser
if command -v open &>/dev/null; then
    open "http://localhost:8000/app"
elif command -v xdg-open &>/dev/null; then
    xdg-open "http://localhost:8000/app"
fi

# Wait for all background processes
wait
