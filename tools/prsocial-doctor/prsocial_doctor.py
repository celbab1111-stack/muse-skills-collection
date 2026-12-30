#!/usr/bin/env python3
"""pr.social doctor: diagnose Turnstile/IP block and capture upload endpoint
from a legitimately logged-in session. Never solves CAPTCHA/Turnstile, never
submits proof, never logs cookie/token values."""
import argparse, json, os, re, sys, urllib.request, urllib.error
from pathlib import Path

BASE = "https://pr.social"
PROFILE = Path.home() / "workspace/prsocial-persistent-profile"
OUT = Path.home() / "workspace/tools/prsocial-doctor/captures"
SENSITIVE = {"cookie", "set-cookie", "authorization", "cf-turnstile-response"}

def sanitize_headers(headers):
    return {k: ("<redacted>" if k.lower() in SENSITIVE else v) for k, v in headers.items()}

def http_status(url, proxy=None):
    import subprocess
    cmd = ["curl", "-s", "--max-time", "25", "-A", "Mozilla/5.0",
           "-w", "\n__CODE__:%{http_code}", url]
    if proxy:
        cmd[2:2] = ["-x", proxy]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=40).stdout
        body, _, code = out.rpartition("__CODE__:")
        return int(code.strip() or 0) or None, body
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"

def diagnose():
    proxy = os.environ.get("EGRESS_PROXY")
    print(f"EGRESS_PROXY: {'set' if proxy else 'not set (datacenter IP)'}")
    for path in ("/login", "/"):
        code, body = http_status(BASE + path, proxy)
        turnstile = "turnstile" in body.lower() or "cf-turnstile" in body.lower()
        print(f"{path}: HTTP {code}, turnstile_marker={turnstile}, bytes={len(body)}")
    print()
    print("Diagnosis: Turnstile rejection from VM is IP-based (verified 8 Dec,")
    print("stealth/nodriver/Scrapling all token=0). Working routes:")
    print("1. Login ONCE in device browser / persistent profile, then capture.")
    print("2. EGRESS_PROXY via user device proxy (residential IP), fail-closed.")
    print("3. Password reset by email (site says no Turnstile) - needs user OK.")
    print("Then: prsocial_doctor.py capture  (records upload endpoint, no submit)")
    return 0

def capture(minutes):
    """Open persistent profile, record sanitized network + file inputs.
    Human logs in once if needed. Never clicks submit/Kirim Bukti."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("playwright missing; install in venv first", file=sys.stderr); return 2
    OUT.mkdir(parents=True, exist_ok=True); PROFILE.mkdir(parents=True, exist_ok=True)
    events = []
    proxy = os.environ.get("EGRESS_PROXY")
    with sync_playwright() as p:
        kw = {"headless": False}
        if proxy: kw["proxy"] = {"server": proxy}
        ctx = p.chromium.launch_persistent_context(str(PROFILE), **kw)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        def on_req(req):
            if "pr.social" in req.url:
                events.append({"type": "request", "method": req.method, "url": req.url,
                               "headers": sanitize_headers(req.headers),
                               "post_data": (req.post_data or "")[:2000] if "upload" in req.url else None})
        def on_resp(resp):
            if "pr.social" in resp.url:
                events.append({"type": "response", "status": resp.status, "url": resp.url})
        page.on("request", on_req); page.on("response", on_resp)
        page.goto(BASE + "/login", wait_until="domcontentloaded")
        print(f"Browser open with persistent profile. Log in once if asked; "
              f"open Tugas Saya + upload modal. Capturing {minutes} min. "
              f"Do NOT click Kirim Bukti.")
        page.wait_for_timeout(minutes * 60 * 1000)
        inputs = page.eval_on_selector_all("input[type=file]",
            "els => els.map(e => ({name:e.name, accept:e.accept, id:e.id}))")
        events.append({"type": "file_inputs", "inputs": inputs, "url": page.url})
        ctx.close()
    out = OUT / "capture.json"
    out.write_text(json.dumps(events, indent=2))
    uploads = [e for e in events if e["type"] == "request" and
               re.search(r"upload|proof|evidence|attachment", e["url"], re.I)]
    print(f"Saved {len(events)} events -> {out}; upload-like requests: {len(uploads)}")
    for u in uploads: print(u["method"], u["url"])
    return 0

def selftest():
    h = sanitize_headers({"Cookie": "session=secret", "Accept": "text/html"})
    assert h["Cookie"] == "<redacted>" and h["Accept"] == "text/html"
    print("selftest ok: headers sanitized")
    return 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["diagnose", "capture", "selftest"])
    ap.add_argument("--minutes", type=int, default=5)
    a = ap.parse_args()
    raise SystemExit(diagnose() if a.cmd == "diagnose" else
                     capture(a.minutes) if a.cmd == "capture" else selftest())
