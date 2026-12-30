#!/bin/bash
# Penjaga pemulihan VM: hidupkan lagi layanan lokal sesudah restart VM.
LOG="/home/hatch/workspace/tools/vm-recovery/recover.log"
ts(){ date '+%F %T %Z'; }
{
echo "[$(ts)] recover mulai"
# 1) Uptime Kuma di 127.0.0.1:3001
code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1:3001/)
if [ "$code" = "000" ]; then
  echo "[$(ts)] kuma mati, start"
  systemctl start uptime-kuma.service
  for i in $(seq 1 12); do sleep 5; code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1:3001/); [ "$code" != "000" ] && break; done
fi
echo "[$(ts)] kuma http=$code"
# 2) Podman hilang sesudah restart VM (install apt tidak awet)
if ! command -v podman >/dev/null 2>&1; then
  echo "[$(ts)] podman hilang, setup ulang"
  bash "/home/hatch/workspace/tools/podman/setup-podman.sh" >> "$LOG" 2>&1
fi
echo "[$(ts)] podman: $(podman --version 2>&1)"
# 3) Symlink blender
[ -x "/home/hatch/workspace/tools/bin/blender" ] || ln -sf "/home/hatch/workspace/tools/blender/blender-5.3.1-linux-x64/blender" "/home/hatch/workspace/tools/bin/blender"
echo "[$(ts)] blender: $("/home/hatch/workspace/tools/bin/blender" --version 2>&1 | head -1)"
echo "[$(ts)] recover selesai"
} >> "$LOG" 2>&1
