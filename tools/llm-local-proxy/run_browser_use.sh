#!/bin/bash
# Jalankan browser-use lokal: Chromium sendiri (proxy relay VM 8888 + CDP)
# + LLM lewat proxy lokal 18787 (kunci asli tetap di Secure Vault).
set -e
CHROME="$HOME/.cache/ms-playwright/chromium-1259/chrome-linux64/chrome"
curl -s -m 3 http://127.0.0.1:18787/ >/dev/null || nohup python3 "$HOME/workspace/tools/llm-local-proxy/proxy.py" > "$HOME/workspace/tools/llm-local-proxy/proxy.log" 2>&1 &
curl -s -m 3 http://127.0.0.1:9223/json/version >/dev/null || nohup "$CHROME" --headless=new --no-sandbox --disable-gpu --remote-debugging-port=9223 --proxy-server=http://127.0.0.1:8888 --user-data-dir=/tmp/browser-use-chrome about:blank > /tmp/browser-use-chrome.log 2>&1 &
sleep 3
curl -s -m 5 http://127.0.0.1:9223/json/version | head -c 200; echo
timeout 240 "$HOME/workspace/tools/browser-use-venv/bin/python" "$HOME/workspace/tools/llm-local-proxy/test_browser_use.py"
