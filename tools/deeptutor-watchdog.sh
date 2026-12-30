#!/usr/bin/env bash
# DeepTutor watchdog — poll backend+frontend, restart bila mati, diam bila sehat.
# Dipanggil berkala oleh cron deeptutor-watchdog (interval 5m).
set -u
HOME_DIR="$HOME/workspace/DeepTutor"
BACKEND="http://127.0.0.1:8001/health/ready"
FRONTEND="http://127.0.0.1:3782/"
LOG="$HOME/workspace/.tmp/deeptutor-watchdog.log"
mkdir -p "$HOME/workspace/.tmp"

# Provider LLM DeepTutor = gateway lokal NVIDIA (127.0.0.1:18765); pastikan hidup.
g=$(curl -s -o /dev/null -w "%{http_code}" --max-time 5 "http://127.0.0.1:18765/v1/models" 2>/dev/null || echo 000)
if [ "$g" != "200" ]; then
  echo "$(date -Is) gateway NVIDIA mati (code=$g) — start" >> "$LOG"
  nohup python3 "$HOME/workspace/tools/codex-nvidia-gateway/gateway.py" >> "$HOME/workspace/tools/codex-nvidia-gateway/gateway.log" 2>&1 &
  sleep 3
  g=$(curl -s -o /dev/null -w "%{http_code}" --max-time 5 "http://127.0.0.1:18765/v1/models" 2>/dev/null || echo 000)
  echo "$(date -Is) gateway start selesai code=$g" >> "$LOG"
fi

# Embedding DeepTutor = Ollama lokal (127.0.0.1:11434, model nomic-embed-text); pastikan hidup.
# Proxy relay 8888 dipakai Ollama hanya untuk pull model (registry.ollama.ai timeout via proxy bawaan).
o=$(curl -s --noproxy '*' -o /dev/null -w "%{http_code}" --max-time 5 "http://127.0.0.1:11434/api/version" 2>/dev/null || echo 000)
if [ "$o" != "200" ]; then
  echo "$(date -Is) Ollama mati (code=$o) — start" >> "$LOG"
  OLLAMA_MODELS="$HOME/workspace/tools/ollama/models" OLLAMA_HOST=127.0.0.1:11434 \
  HTTPS_PROXY=http://127.0.0.1:8888 HTTP_PROXY=http://127.0.0.1:8888 \
  https_proxy=http://127.0.0.1:8888 http_proxy=http://127.0.0.1:8888 \
  NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1 TMPDIR="$HOME/workspace/.tmp" \
  nohup "$HOME/workspace/tools/ollama/bin/ollama" serve >> "$HOME/workspace/.tmp/ollama.log" 2>&1 &
  sleep 5
  o=$(curl -s --noproxy '*' -o /dev/null -w "%{http_code}" --max-time 5 "http://127.0.0.1:11434/api/version" 2>/dev/null || echo 000)
  echo "$(date -Is) Ollama start selesai code=$o" >> "$LOG"
fi

b=$(curl -s -o /dev/null -w "%{http_code}" --max-time 8 "$BACKEND" 2>/dev/null || echo 000)
f=$(curl -s -o /dev/null -w "%{http_code}" --max-time 8 "$FRONTEND" 2>/dev/null || echo 000)

if [ "$b" = "200" ] && { [ "$f" = "200" ] || [ "$f" = "307" ]; }; then
  echo "HEALTHY backend=$b frontend=$f gateway=$g ollama=$o"
  exit 0
fi

# Jangan ganggu bila launcher masih membangun frontend (build pertama bisa lama).
if pgrep -f "next-build|scripts/build.mjs" >/dev/null 2>&1; then
  echo "BUILDING backend=$b frontend=$f (frontend sedang di-build, tidak di-restart)"
  exit 0
fi

echo "$(date -Is) UNHEALTHY backend=$b frontend=$f — restart" >> "$LOG"
# NO_PROXY bersih: entri [::1] dari env bawaan membuat httpx gagal parse (Invalid port ':1]') saat RAG memanggil Ollama.
export DEEPTUTOR_HOME="$HOME_DIR" TMPDIR="$HOME/workspace/.tmp" NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1 DEEPTUTOR_BACKEND_READY_TIMEOUT=300
# VM diganti sistem: launcher.json bisa menunjuk PID lama yang sudah tidak ada,
# sehingga start menolak ("already running") padahal server mati. Bersihkan bila PID-nya mati.
LJ="$HOME_DIR/data/user/runtime/launcher.json"
if [ -f "$LJ" ]; then
  lpid=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('pid',''))" "$LJ" 2>/dev/null || echo "")
  # PID lama bisa dipakai ulang proses lain sesudah VM diganti: basi bila PID mati
  # ATAU cmdline-nya bukan launcher DeepTutor.
  if [ -n "$lpid" ] && { ! kill -0 "$lpid" 2>/dev/null || ! tr '\0' ' ' < "/proc/$lpid/cmdline" 2>/dev/null | grep -qi deeptutor; }; then
    echo "$(date -Is) launcher.json basi (PID $lpid mati/bukan DeepTutor) — dibersihkan" >> "$LOG"
    rm -f "$LJ" "$HOME_DIR/data/user/runtime/launcher.stop"
  fi
fi
"$HOME_DIR/.venv/bin/deeptutor" stop --home "$HOME_DIR" >> "$LOG" 2>&1 || true
sleep 3
cd "$HOME_DIR" || exit 1
nohup "$HOME_DIR/.venv/bin/deeptutor" start --detach --no-browser >> "$LOG" 2>&1 &
# Tunggu sampai benar-benar sehat (maks ~90 detik) supaya laporan tidak
# menyebut backend/frontend 000 padahal server hanya lambat bangun.
b2=000; f2=000
for _ in $(seq 1 18); do
  sleep 5
  b2=$(curl -s -o /dev/null -w "%{http_code}" --max-time 8 "$BACKEND" 2>/dev/null || echo 000)
  f2=$(curl -s -o /dev/null -w "%{http_code}" --max-time 8 "$FRONTEND" 2>/dev/null || echo 000)
  if [ "$b2" = "200" ] && { [ "$f2" = "200" ] || [ "$f2" = "307" ]; }; then
    break
  fi
done
echo "RESTARTED backend=$b2 frontend=$f2 (sebelumnya backend=$b frontend=$f)"
echo "$(date -Is) restart selesai backend=$b2 frontend=$f2" >> "$LOG"
