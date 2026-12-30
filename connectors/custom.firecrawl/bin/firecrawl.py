#!/usr/bin/env python3
"""Firecrawl helper. Key asli tidak pernah ada di file: surrogate Secure Vault
ditambahkan per-request, hanya ke api.firecrawl.dev."""
import json, sys, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        raise RuntimeError("redirect refused")

def call(method, path, payload=None):
    body = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request("https://api.firecrawl.dev" + path, data=body, method=method,
        headers={"Content-Type": "application/json"})
    add_surrogate_to_request(req, "custom.firecrawl", allowed_hosts=["api.firecrawl.dev"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=90) as r:
            return r.status, read_json_response(r)
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode("utf-8", "replace")[:500]}

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "scrape" and len(sys.argv) > 2:
        status, d = call("POST", "/v2/scrape", {"url": sys.argv[2], "formats": ["markdown"]})
        print("HTTP", status, "success:", d.get("success"))
        md = (d.get("data") or {}).get("markdown") or ""
        print(md[:800] if md else json.dumps(d)[:800])
    elif cmd == "credits":
        status, d = call("GET", "/v2/team/credit-usage")
        print("HTTP", status, json.dumps(d)[:800])
    else:
        print("usage: firecrawl.py scrape <url> | credits"); raise SystemExit(2)
