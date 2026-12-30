#!/usr/bin/env python3
"""FreeAI (freeai.com) helper — OpenAI-compatible free coding-agent API.

Credential lives in Secure Vault connection custom.freeai (token "muse-router",
created 13 Dec 2026). Never put the token in this file, env, or chat.
Base URL https://www.freeai.com/api/v1, model auto/coding:free,
limit 100 requests/minute per account, no daily cap (per settings page).
"""
import json, sys, time, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused")

def ask(prompt, model="auto/coding:free"):
    body = json.dumps({"model": model,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://www.freeai.com/api/v1/chat/completions",
                                 data=body,
                                 headers={"Content-Type": "application/json"},
                                 method="POST")
    add_surrogate_to_request(req, "custom.freeai", allowed_hosts=["www.freeai.com"])
    t0 = time.time()
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=120) as r:
            d = read_json_response(r)
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:500]}")
        return 1
    dt = time.time() - t0
    try:
        print(d["choices"][0]["message"]["content"].strip())
        print(f"[freeai model={d.get('model')} latency={dt:.1f}s]", file=sys.stderr)
    except Exception:
        print(json.dumps(d)[:1000])
    return 0

if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "ask":
        raise SystemExit(ask(" ".join(sys.argv[2:])))
    print('usage: freeai.py ask "prompt"')
    raise SystemExit(2)
