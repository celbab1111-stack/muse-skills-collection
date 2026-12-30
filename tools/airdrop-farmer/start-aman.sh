#!/usr/bin/env bash
# Start Airdrop Farmer mode aman: localhost saja, mode private key MATI (LUMAO_KEYS=0),
# headless (tanpa jendela browser otomatis), tanpa auto-start sistem.
# Auto-update juga mati karena folder ini checkout git (.git ada).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p data
if [ -f data/server-aman.pid ] && kill -0 "$(cat data/server-aman.pid)" 2>/dev/null; then
  echo "Sudah jalan, PID $(cat data/server-aman.pid)"
  exit 0
fi
LUMAO_KEYS=0 LUMAO_HEADLESS=1 nohup node server.mjs >> data/server-aman.log 2>&1 &
echo $! > data/server-aman.pid
# Server mati sendiri bila tidak ada jendela yang ping dalam 120 detik;
# keepalive ini ping tiap 60 detik supaya tetap hidup di VM.
nohup bash -c 'while true; do curl -s -o /dev/null "http://127.0.0.1:17880/api/ping?w=keepalive-aman"; sleep 60; done' >> data/keepalive.log 2>&1 &
echo $! > data/keepalive.pid
for _ in $(seq 1 40); do
  [ -f data/url.txt ] && break
  sleep 0.5
done
echo "Server PID $(cat data/server-aman.pid), keepalive PID $(cat data/keepalive.pid)"
echo "URL lokal (dengan kunci akses) ada di data/url.txt"
