#!/bin/bash
# Start gateway if needed, load gateway token, run codex
set +x
if ! curl -s http://127.0.0.1:18765/v1/models >/dev/null 2>&1; then
  nohup python3 "$HOME/workspace/tools/codex-nvidia-gateway/gateway.py" >> "$HOME/workspace/tools/codex-nvidia-gateway/gateway.log" 2>&1 &
  sleep 1
fi
set -a; . "$HOME/.config/nvidia/agent.env"; set +a
exec codex "$@"
