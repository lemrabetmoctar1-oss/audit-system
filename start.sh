#!/bin/bash
# Agent Hub — Start Script
# Starts the web dashboard at http://localhost:3000

cd /Users/walata/audit-system
source venv/bin/activate

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║   ⚡  A G E N T   H U B                   ║"
echo "║   Starting web dashboard...              ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# Install npm deps for dashboard if needed
if [ ! -d "dashboard/ui/node_modules" ]; then
    echo "Installing npm dependencies..."
    cd dashboard/ui && npm install && npm run build && cd ../..
fi

# Start the server
python dashboard/api/app.py
