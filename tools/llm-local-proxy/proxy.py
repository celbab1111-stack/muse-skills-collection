#!/usr/bin/env python3
"""Proxy LLM lokal OpenAI-compatible untuk browser-use/Stagehand/Skyvern.
Kunci asli tidak pernah ada di file/env: surrogate Secure Vault ditambahkan
per-request oleh dynamic_credentials, hanya ke host terdaftar openrouter.ai.
"""
import json, sys, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request

UPSTREAM = "https://openrouter.ai/api/v1/chat/completions"
PORT = 18787

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        raise RuntimeError("redirect refused")

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, body):
        b = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)
    def do_GET(self):
        if self.path.rstrip("/").endswith("/models"):
            self._send(200, {"object":"list","data":[{"id":"openrouter/free","object":"model"}]})
        else:
            self._send(200, {"ok": True, "service": "llm-local-proxy"})
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b"{}"
        try:
            payload = json.loads(raw)
        except Exception:
            payload = {}
        payload.pop("stream", None)
        if not payload.get("model") or payload["model"] in ("local", "dummy"):
            payload["model"] = "openrouter/free"
        body = json.dumps(payload).encode()
        req = urllib.request.Request(UPSTREAM, data=body, method="POST",
            headers={"Content-Type":"application/json",
                     "User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"})
        add_surrogate_to_request(req, "custom.openrouter", allowed_hosts=["openrouter.ai"])
        try:
            with urllib.request.build_opener(NoRedirect()).open(req, timeout=120) as r:
                self._send(r.status, r.read())
        except urllib.error.HTTPError as e:
            self._send(e.code, e.read())
        except Exception as e:
            self._send(502, {"error": f"{type(e).__name__}: {e}"})

if __name__ == "__main__":
    print(f"llm-local-proxy http://127.0.0.1:{PORT}/v1", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
