#!/usr/bin/env bash
# Nyalakan server connector VM + pengambil antrean HP, persisten via nohup.
# systemd user tidak tersedia di VM ini, jadi watchdog = skrip ini +
# pemeriksaan berkala (jalankan lagi kapan pun; aman bila sudah jalan).
set -u
cd "$(dirname "$0")"
mkdir -p logs jobs
start_one() {
  local name="$1"; shift
  if [ -f "logs/$name.pid" ] && kill -0 "$(cat "logs/$name.pid")" 2>/dev/null; then
    echo "$name sudah jalan (pid $(cat "logs/$name.pid"))"
    return
  fi
  nohup "$@" >> "logs/$name.out" 2>&1 &
  echo $! > "logs/$name.pid"
  echo "$name dinyalakan (pid $!)"
}
start_one server python3 server.py
start_one poller python3 phone_poller.py --loop
sleep 2
curl -s -o /dev/null -w "server lokal HTTP %{http_code} (401 tanpa token = benar)\n" \
  http://127.0.0.1:8767/ping || echo "server lokal belum menjawab"
