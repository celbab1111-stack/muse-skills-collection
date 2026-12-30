#!/usr/bin/env bash
set -euo pipefail
export PATH="$HOME/.npm-global/bin:$PATH"
if ! curl -s -o /dev/null --max-time 2 http://127.0.0.1:18765/v1/models; then
  nohup python3 "$HOME/workspace/tools/codex-nvidia-gateway/gateway.py" >> "$HOME/workspace/tools/codex-nvidia-gateway/gateway.log" 2>&1 &
  sleep 2
fi
set -a
. "$HOME/.config/nvidia/agent.env"
set +a
exec openclaw "$@"
