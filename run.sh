#!/bin/bash
# 🌾 AgriSense One-Command Launcher
# Launches the AgriSense web portal with continuous animated AgriLogin, Sign-Up, and Dashboard flow.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Free port 8501 if previously bound
fuser -k 8501/tcp >/dev/null 2>&1 || true

if [ -f "venv/bin/streamlit" ]; then
    STREAMLIT_EXEC="venv/bin/streamlit"
elif command -v streamlit >/dev/null 2>&1; then
    STREAMLIT_EXEC="streamlit"
else
    echo "❌ Error: Streamlit was not found in venv or PATH."
    exit 1
fi

echo "=================================================="
echo "🌾 Starting AgriSense Karnataka Web Portal..."
echo "🌐 URL: http://localhost:8501"
echo "=================================================="
echo ""

exec $STREAMLIT_EXEC run app/app.py --server.port 8501 --server.address 0.0.0.0 --server.headless true --browser.gatherUsageStats false
