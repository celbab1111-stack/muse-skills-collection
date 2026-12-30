#!/usr/bin/env bash
# Stop Airdrop Farmer mode aman (server + keepalive).
set -uo pipefail
cd "$(dirname "$0")"
for f in data/keepalive.pid data/server-aman.pid; do
  if [ -f "$f" ]; then
    pid="$(cat "$f")"
    if kill -0 "$pid" 2>/dev/null; then
      kill "$pid" && echo "Dihentikan PID $pid ($f)"
    else
      echo "PID $pid ($f) sudah tidak jalan"
    fi
    rm -f "$f"
  fi
done
