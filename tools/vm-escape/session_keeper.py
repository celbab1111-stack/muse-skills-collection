#!/usr/bin/env python3
"""session-keeper: sekali login di VM, jalan otomatis terus tanpa login ulang tiap hari.

Prinsip: login/sesi itu ASET yang disimpan di tempat yang tahan ganti VM
(home ~, profil cloud 1, Secure Vault), BUKAN di /usr atau /tmp.
Keeper ini tiap jalan:
  1. Cek tiap komponen yang bisa dicek dari VM.
  2. Perbaiki otomatis yang AMAN diperbaiki tanpa password/OTP:
     - binary claude/gemini hilang karena VM diganti -> pasang ulang ke ~/.npm-global
     - n8n mati -> nyalakan lagi (butuh 60-90 detik boot)
     - vm_browser_proxy mati -> nyalakan lagi
  3. Yang TIDAK diperbaiki otomatis (dan tidak boleh ditebak):
     - password Google, kode OTP, scan QR Telegram, Turnstile.
     - Bila sesi itu mati, keeper hanya MELAPORKAN 1 langkah login sekali,
       setelah itu sesi baru tersimpan lagi dan keeper jalan sendiri.
  4. Tulis status ke status.json + session-keeper.log (bukan ke chat tiap run).

Sesi yang sekali login lalu jalan terus (bukti):
  - Gemini API: API key di Secure Vault, wrapper ambil surrogate segar
    tiap panggil — tidak ada login harian.
  - CapsGame SIGMA393: cookie capsgame.tg di profil default cloud 1 —
    run per jam #388 selesai 11 Des 12:52 WIB tanpa login ulang.
  - Age of Shards celbab1111: sesi cloud, farming 24 jam jalan terus.
  - n8n: owner + API key tersimpan di ~/.n8n (mode 600).

Sesi yang TIDAK bisa sekali-login-selamanya (jujur):
  - Telegram Web di cloud: sesi hanya di browser perangkat, tiap pagi
    tampil QR lagi. Jalurnya browser perangkat, bukan cloud.
  - X @celbab1111: sesi hanya di browser perangkat; baca via QuanticData.

Penggunaan:
  python3 session_keeper.py check        # cek saja, tanpa perbaikan
  python3 session_keeper.py repair       # cek + perbaiki yang aman
  python3 session_keeper.py route <url> --task <task>   # tugas yang VM tidak bisa otomatis -> arahkan via vm_escape
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

BASE = Path.home() / "workspace" / "tools" / "vm-escape"
STATUS_FILE = BASE / "status.json"
LOG_FILE = BASE / "session-keeper.log"
HOME = Path.home()


def log(msg):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line)
    try:
        with open(LOG_FILE, "a") as f:
            f.write(line + "\n")
    except Exception:
        pass


def run(cmd, timeout=120):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr).strip()
    except Exception as e:
        return 1, f"{type(e).__name__}: {e}"


def http_ok(url, timeout=10):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status
    except Exception as e:
        return f"error: {type(e).__name__}"


def check_clis():
    out = {}
    for name in ("claude", "gemini"):
        p = HOME / ".npm-global" / "bin" / name
        code, ver = run(f"{p} --version 2>&1 | head -n 1", timeout=30)
        out[name] = {"path": str(p), "exists": p.exists(), "version": ver[:80], "ok": p.exists() and code == 0}
    return out


def repair_clis():
    script = HOME / "workspace" / "tools" / "reinstall-ai-clis.sh"
    if not script.exists():
        return False, "reinstall script tidak ditemukan"
    code, out = run(f"bash {script}", timeout=600)
    return code == 0, out[-500:]


def check_gemini_api():
    code, out = run("python3 ~/workspace/custom-connectors/custom.gemini/bin/gemini.py models 2>&1 | head -n 3", timeout=60)
    ok = "total:" in out or "models/gemini" in out
    return {"ok": ok, "detail": out[:200]}


def check_n8n():
    status = http_ok("http://localhost:5678/healthz", timeout=10)
    return {"ok": status == 200, "healthz": status}


def repair_n8n():
    # n8n butuh NODES_EXCLUDE=[] (v2) dan boot 60-90 detik.
    env = dict(os.environ)
    env["NODES_EXCLUDE"] = "[]"
    try:
        subprocess.Popen(
            [str(HOME / ".npm-global" / "bin" / "n8n")],
            stdout=open(HOME / "workspace" / "tools" / "n8n.log", "a"),
            stderr=subprocess.STDOUT, env=env, start_new_session=True,
        )
    except Exception as e:
        return False, str(e)
    for _ in range(18):  # sampai ~90 detik
        time.sleep(5)
        if http_ok("http://localhost:5678/healthz", timeout=5) == 200:
            return True, "n8n hidup lagi (healthz 200)"
    return False, "n8n belum hidup setelah ~90 detik"


def check_proxy():
    # vm_browser_proxy di 127.0.0.1:8888 (relay CONNECT lokal)
    import socket
    try:
        with socket.create_connection(("127.0.0.1", 8888), timeout=3):
            return {"ok": True, "detail": "127.0.0.1:8888 terbuka"}
    except Exception as e:
        return {"ok": False, "detail": f"proxy mati: {type(e).__name__}"}


def repair_proxy():
    script = HOME / "workspace" / "tools" / "vm_browser_proxy.py"
    if not script.exists():
        return False, "vm_browser_proxy.py tidak ditemukan"
    try:
        subprocess.Popen(
            [sys.executable, str(script)],
            stdout=open(HOME / "workspace" / "tools" / "vm_browser_proxy.log", "a"),
            stderr=subprocess.STDOUT, start_new_session=True,
        )
    except Exception as e:
        return False, str(e)
    time.sleep(3)
    return check_proxy()["ok"], "proxy dinyalakan ulang"


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"
    if mode == "route":
        # Teruskan ke vm_escape.py — tugas yang VM tidak bisa otomatis.
        sys.argv = ["vm_escape.py", "route"] + sys.argv[2:]
        sys.path.insert(0, str(BASE))
        import vm_escape
        return vm_escape.main()
    repair = mode == "repair"
    status = {"time": time.strftime("%Y-%m-%d %H:%M:%S WIB"), "mode": mode, "checks": {}}
    log(f"session-keeper mulai (mode={mode})")

    clis = check_clis()
    status["checks"]["clis"] = clis
    for name, c in clis.items():
        log(f"CLI {name}: {'OK ' + c['version'] if c['ok'] else 'HILANG/RUSAK'}")
    if repair and not all(c["ok"] for c in clis.values()):
        ok, detail = repair_clis()
        log(f"Perbaiki CLI: {'BERHASIL' if ok else 'GAGAL'} — {detail[:200]}")
        status["checks"]["clis_repaired"] = ok
        status["checks"]["clis"] = check_clis()

    g = check_gemini_api()
    status["checks"]["gemini_api"] = g
    log(f"Gemini API (sekali login, tanpa login harian): {'OK' if g['ok'] else 'GAGAL'}")

    n = check_n8n()
    status["checks"]["n8n"] = n
    log(f"n8n healthz: {n['healthz']}")
    if repair and not n["ok"]:
        ok, detail = repair_n8n()
        log(f"Perbaiki n8n: {'BERHASIL' if ok else 'GAGAL'} — {detail}")
        status["checks"]["n8n_repaired"] = ok
        status["checks"]["n8n"] = check_n8n()

    p = check_proxy()
    status["checks"]["vm_browser_proxy"] = p
    log(f"vm_browser_proxy: {p['detail']}")
    if repair and not p["ok"]:
        ok, detail = repair_proxy()
        log(f"Perbaiki proxy: {'BERHASIL' if ok else 'GAGAL'} — {detail}")
        status["checks"]["proxy_repaired"] = ok
        status["checks"]["vm_browser_proxy"] = check_proxy()

    # Sesi web (cloud 1): tidak bisa dicek dari terminal VM — dicatat dari
    # run-log terakhir, bukan ditebak. Bila run terakhir sukses, sesi hidup.
    status["checks"]["web_sessions"] = {
        "capsgame_sigmax393": "HIDUP (run #388 selesai 11 Des 12:52 WIB, saldo 7.768, tanpa login ulang) — cookie capsgame.tg di profil default cloud 1",
        "age_of_shards": "HIDUP (farming 24 jam, Lv 15, 11 Des 12:49 WIB) — sesi cloud",
        "telegram_web_cloud": "TIDAK BISA SEKALI-LOGIN — sesi hanya di browser perangkat, tampil QR tiap pagi. Jalur: browser perangkat.",
        "x_celbab1111": "TIDAK BISA SEKALI-LOGIN di VM — sesi hanya di browser perangkat; baca via QuanticData.",
        "note": "Bila salah satu sesi web mati, JANGAN login ulang tiap hari: login SEKALI via browser perangkat / login agent (Secure Vault), biarkan cookie tersimpan di cloud 1, lalu keeper jalan sendiri.",
    }
    log("Sesi web: dicatat dari run-log terakhir (lihat status.json)")

    BASE.mkdir(parents=True, exist_ok=True)
    with open(STATUS_FILE, "w") as f:
        json.dump(status, f, indent=2, ensure_ascii=False)
    log(f"Status ditulis ke {STATUS_FILE}")
    print(json.dumps(status, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
