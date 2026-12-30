#!/bin/bash
# Pastikan proxy LLM lokal hidup; nyalakan ulang bila mati. Idempoten.
if curl -s -m 3 http://127.0.0.1:18787/ >/dev/null 2>&1; then
  echo "llm-local-proxy sudah hidup"
else
  nohup python3 "$HOME/workspace/tools/llm-local-proxy/proxy.py" >> "$HOME/workspace/tools/llm-local-proxy/proxy.log" 2>&1 &
  sleep 2
  curl -s -m 5 http://127.0.0.1:18787/ && echo " <- dinyalakan ulang"
fi
