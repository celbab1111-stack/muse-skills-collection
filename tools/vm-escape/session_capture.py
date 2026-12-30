#!/usr/bin/env python3
"""session_capture: tangkap/impor + verifikasi sesi login (vm-escape v3).

Jalur sahnya: user login SEKALI di browser perangkat (IP rumah lolos
Turnstile) atau di profil persisten VM lewat IP residensial, lalu sesi
itu ditangkap sekali dan dipakai ulang dari VM — tanpa login ulang,
tanpa solver CAPTCHA, tanpa menebak password/OTP.

Perintah:
  capture <layanan>   Ekspor storage_state (cookie+localStorage) dari
                      profil persisten layanan itu ke
                      profiles/<layanan>/storage-state.json (mode 600).
                      File lama di-backup dulu. Satu sesi saja: menolak
                      bila profil sedang dipakai proses Chromium lain.
  import <layanan> --from <file>
                      Impor storage_state hasil tangkapan dari perangkat
                      (file JSON Playwright storage_state) ke profil
                      layanan, backup dulu, validasi struktur.
  verify <layanan>    Satu request BACA memakai cookie tersimpan,
                      laporkan status HTTP + nama cookie sesi yang ada.
  status [layanan]    Ringkasan kesiapan sesi tiap layanan (JSON).

Nilai cookie/token TIDAK PERNAH dicetak atau dilog — hanya nama cookie,
jumlah, domain, dan status HTTP.

Butuh Playwright untuk `capture`: pakai python venv yang ada, mis.
  ~/workspace/tools/scrapling-venv/bin/python session_capture.py capture prsocial
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

HOME = Path.home()
BASE = HOME / "workspace" / "tools" / "vm-escape"
PROFILES = BASE / "profiles"

SERVICES = {
    "prsocial": {
        "domain": "pr.social",
        "profile_dir": PROFILES / "prsocial",
        "verify_url": "https://pr.social/",
        "session_cookie_hints": ("session", "auth", "token", "sid"),
    },
    "x": {
        "domain": "x.com",
        "profile_dir": PROFILES / "x",
        "verify_url": "https://x.com/",
        "session_cookie_hints": ("auth_token", "ct0", "twid"),
    },
    "telegram": {
        "domain": "web.telegram.org",
        "profile_dir": HOME / "workspace" / "telegram-persistent-profile",
        "verify_url": "https://web.telegram.org/a/",
        "session_cookie_hints": ("stel", "session"),
    },
    "example": {  # target aman untuk tes alat
        "domain": "example.com",
        "profile_dir": PROFILES / "example",
        "verify_url": "https://example.com/",
        "session_cookie_hints": ("session",),
    },
}


def state_path(svc):
    return SERVICES[svc]["profile_dir"] / "storage-state.json"


def backup_file(path):
    if not path.exists():
        return None
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dest = path.with_name(f"{path.stem}.backup-{stamp}{path.suffix}")
    shutil.copy2(path, dest)
    os.chmod(dest, 0o600)
    return str(dest)


def profile_in_use(profile_dir):
    """True bila ada proses Chromium yang memegang profil ini (satu sesi saja)."""
    try:
        out = subprocess.run(["pgrep", "-af", "chrom"], capture_output=True,
                             text=True, timeout=10).stdout
    except Exception:
        return False
    return str(profile_dir) in out


def load_state(svc):
    p = state_path(svc)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text())
    except Exception:
        return None


def summarize_state(svc, state):
    domain = SERVICES[svc]["domain"]
    cookies = (state or {}).get("cookies") or []
    mine = [c for c in cookies if domain in (c.get("domain") or "")]
    names = sorted({c.get("name") for c in mine if c.get("name")})
    hints = SERVICES[svc]["session_cookie_hints"]
    session_names = [n for n in names if any(h in n.lower() for h in hints)]
    origins = (state or {}).get("origins") or []
    return {
        "service": svc,
        "state_file": str(state_path(svc)),
        "state_exists": state is not None,
        "cookies_total": len(cookies),
        "cookies_for_domain": len(mine),
        "cookie_names": names,
        "session_cookie_names": session_names,
        "localstorage_origins": len(origins),
    }


def cmd_status(svc=None):
    svcs = [svc] if svc else list(SERVICES)
    out = {}
    for s in svcs:
        info = summarize_state(s, load_state(s))
        info["profile_dir"] = str(SERVICES[s]["profile_dir"])
        info["profile_exists"] = SERVICES[s]["profile_dir"].exists()
        info["session_ready"] = bool(info["session_cookie_names"])
        out[s] = info
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


def cmd_capture(svc):
    info = SERVICES[svc]
    profile = info["profile_dir"]
    profile.mkdir(parents=True, exist_ok=True)
    if profile_in_use(profile):
        print(json.dumps({"ok": False, "service": svc,
                          "detail": "Profil sedang dipakai sesi Chromium lain — "
                                    "satu sesi saja, capture ditolak agar tidak konflik."},
                         ensure_ascii=False))
        return 1
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(json.dumps({"ok": False, "service": svc,
                          "detail": "Playwright tidak ada di python ini. Jalankan dengan "
                                    "~/workspace/tools/scrapling-venv/bin/python"},
                         ensure_ascii=False))
        return 1
    dest = state_path(svc)
    backup = backup_file(dest)
    proxy = os.environ.get("VM_BROWSER_PROXY", "http://127.0.0.1:8888")
    launch = {"headless": True,
              "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
    # Proxy VM hanya bila port-nya hidup; tanpa proxy pun capture lokal jalan.
    import socket
    try:
        with socket.create_connection(("127.0.0.1", 8888), timeout=2):
            launch["proxy"] = {"server": proxy}
    except Exception:
        pass
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(str(profile), **launch)
        try:
            ctx.storage_state(path=str(dest))
        finally:
            ctx.close()
    os.chmod(dest, 0o600)
    summary = summarize_state(svc, load_state(svc))
    summary.update({"ok": True, "backup": backup,
                    "detail": "storage_state diekspor dari profil persisten; "
                              "nilai cookie tidak dicetak."})
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


def cmd_import(svc, src):
    src_path = Path(src).expanduser()
    if not src_path.exists():
        print(json.dumps({"ok": False, "detail": f"File sumber tidak ada: {src_path}"},
                         ensure_ascii=False))
        return 1
    try:
        state = json.loads(src_path.read_text())
    except Exception as e:
        print(json.dumps({"ok": False, "detail": f"JSON tidak valid: {type(e).__name__}"},
                         ensure_ascii=False))
        return 1
    if not isinstance(state, dict) or not isinstance(state.get("cookies"), list):
        print(json.dumps({"ok": False,
                          "detail": "Bukan format Playwright storage_state (butuh objek dengan daftar cookies)."},
                         ensure_ascii=False))
        return 1
    profile = SERVICES[svc]["profile_dir"]
    profile.mkdir(parents=True, exist_ok=True)
    if profile_in_use(profile):
        print(json.dumps({"ok": False, "service": svc,
                          "detail": "Profil sedang dipakai sesi lain — impor ditolak (satu sesi saja)."},
                         ensure_ascii=False))
        return 1
    dest = state_path(svc)
    backup = backup_file(dest)
    dest.write_text(json.dumps(state))
    os.chmod(dest, 0o600)
    summary = summarize_state(svc, state)
    summary.update({"ok": True, "backup": backup,
                    "detail": "Sesi diimpor; verifikasi dengan `verify` sebelum dipakai."})
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


def cmd_verify(svc):
    info = SERVICES[svc]
    state = load_state(svc)
    summary = summarize_state(svc, state)
    if state is None:
        summary.update({"ok": False, "verified": False,
                        "detail": "Belum ada storage-state.json — capture/impor sesi dulu "
                                  "(login sekali di perangkat atau via IP residensial)."})
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return 1
    domain = info["domain"]
    cookies = [c for c in (state.get("cookies") or [])
               if domain in (c.get("domain") or "") and c.get("name") and c.get("value")]
    headers = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                             "Chrome/120 Safari/537.36"}
    if cookies:
        headers["Cookie"] = "; ".join(f"{c['name']}={c['value']}" for c in cookies)
    req = urllib.request.Request(info["verify_url"], headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            status, final_url = r.status, r.geturl()
            r.read(2048)
    except urllib.error.HTTPError as e:
        status, final_url = e.code, e.geturl()
    except Exception as e:
        summary.update({"ok": False, "verified": False,
                        "detail": f"Request verifikasi gagal: {type(e).__name__}: {e}"})
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return 1
    redirected_to_login = "login" in final_url.lower()
    summary.update({
        "ok": True,
        "verify_url": info["verify_url"],
        "http_status": status,
        "final_url": final_url,
        "redirected_to_login": redirected_to_login,
        "verified": bool(summary["session_cookie_names"]) and status == 200
                    and not redirected_to_login,
        "detail": ("Sesi tampak hidup: cookie sesi ada, HTTP 200, tidak dialihkan ke login."
                   if summary["session_cookie_names"] and status == 200
                   and not redirected_to_login else
                   "Belum terbukti login: cookie sesi tidak ada / status bukan 200 / "
                   "dialihkan ke login. Halaman publik 200 saja bukan bukti sesi."),
    })
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


def main():
    p = argparse.ArgumentParser(description="Tangkap/impor/verifikasi sesi login tanpa mencetak nilai cookie.")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("capture", "verify"):
        sp = sub.add_parser(name)
        sp.add_argument("service", choices=list(SERVICES))
    sp = sub.add_parser("import")
    sp.add_argument("service", choices=list(SERVICES))
    sp.add_argument("--from", dest="src", required=True)
    sp = sub.add_parser("status")
    sp.add_argument("service", nargs="?", choices=list(SERVICES))
    args = p.parse_args()
    if args.cmd == "capture":
        return cmd_capture(args.service)
    if args.cmd == "import":
        return cmd_import(args.service, args.src)
    if args.cmd == "verify":
        return cmd_verify(args.service)
    return cmd_status(args.service)


if __name__ == "__main__":
    sys.exit(main())
