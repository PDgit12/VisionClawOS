#!/bin/bash

# ==============================================================================
# VisionClaw OS Boot Sequence
# ==============================================================================
# This script spins up the local ZeroClaw VLM Gateway in the background
# and connects the Python Orchestrator CLI to the live Llama 3.2 model.

# Colors for terminal output
GREEN='\033[1;32m'
CYAN='\033[1;36m'
YELLOW='\033[1;33m'
RED='\033[1;31m'
NC='\033[0m'

echo -e "${CYAN}=================================================${NC}"
echo -e "${CYAN}      INITIATING VISIONCLAW OS BOOT SEQUENCE      ${NC}"
echo -e "${CYAN}=================================================${NC}"

# Check if ZeroClaw binary exists in the workspace
if [ ! -f "../zeroclaw" ]; then
    echo -e "${RED}[ERROR] Expected the 'zeroclaw' binary in /Users/piyushdua/Desktop/Bot/zeroclaw, but it was not found.${NC}"
    echo "Please ensure the binary is placed correctly."
    exit 1
fi

echo -e "${YELLOW}[SVC] Spawning ZeroClaw Local Inference Gateway...${NC}"

# Stop any lingering zeroclaw processes
pkill -f "zeroclaw gateway" > /dev/null 2>&1

# Start ZeroClaw gateway in the background
../zeroclaw gateway > zeroclaw_gateway.log 2>&1 &
Z_PID=$!

echo -e "${GREEN}[OK] ZeroClaw Gateway is live (PID: $Z_PID). Logs routing to zeroclaw_gateway.log${NC}"
echo -e "${YELLOW}[WAIT] Allowing VLM engine to warm up (3 seconds)...${NC}"
sleep 3

echo -e "${YELLOW}[APP] Launching Python Cognitive Orchestrator...${NC}"

# Run the VisionClaw CLI
python main.py

echo -e "${CYAN}\nShutting down VisionClaw OS...${NC}"
echo -e "${YELLOW}[KILL] Terminating ZeroClaw Local Inference Gateway (PID: $Z_PID)...${NC}"
kill $Z_PID > /dev/null 2>&1
echo -e "${GREEN}[OK] All processes terminated. Goodbye.${NC}"
