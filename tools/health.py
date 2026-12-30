#!/usr/bin/env python3
"""Health check — satu perintah untuk tahu apa yang rusak sebelum jalan.

Cek (tanpa menampilkan token/kunci apa pun):
  - Binance bisa dijangkau dari VM ini (data-api.binance.vision, fallback api.binance.com)
  - Telegram getMe via helper custom.telegram (404 = token/URL belum benar, 401 = token salah)
  - file penting ada: bot.py, crypto.db, draft bring-the-humans, entri token-radar
  - disk + python + requests
Pakai: python3 health.py
"""
import os, sys, shutil, subprocess, json
import requests

def check_binance():
    for base in ["https://data-api.binance.vision/api/v3",
                 "https://api.binance.com/api/v3"]:
        try:
            r = requests.get(f"{base}/ticker/price",
                             params={"symbol": "BTCUSDT"}, timeout=10)
            if r.status_code == 200:
                return True, f"OK via {base} — BTC {r.json()['price']}"
        except Exception as e:
            last = str(e)
    return False, f"GAGAL semua endpoint Binance (terakhir: {last[:120]})"

def check_telegram():
    helper = os.path.expanduser("~/workspace/custom-connectors/custom.telegram/bin/telegram.py")
    if not os.path.exists(helper):
        return False, "helper telegram.py tidak ada"
    try:
        p = subprocess.run([sys.executable, helper, "getMe"],
                           capture_output=True, text=True, timeout=35)
        out = p.stdout + p.stderr
        if '"ok": true' in out or '"ok":true' in out:
            return True, "OK — getMe berhasil"
        last_line = [l for l in out.strip().splitlines() if l.strip()][-1] if out.strip() else ""
        if "404" in out:
            return False, "GAGAL 404 — URL/token tidak terbentuk dengan benar (bukan sekadar token salah). Butuh token BotFather yang benar."
        return False, f"GAGAL — {last_line[:200]}"
    except Exception as e:
        return False, f"GAGAL jalankan helper: {e}"

def main():
    print("== Health check — Secure VM ==")
    ok, msg = check_binance()
    print(f"[{'OK' if ok else 'X'}] Binance: {msg}")
    ok2, msg2 = check_telegram()
    print(f"[{'OK' if ok2 else 'X'}] Telegram: {msg2}")
    total, used, free = shutil.disk_usage(os.path.expanduser("~"))
    print(f"[OK] Disk: {free//(1024**3)} GB kosong dari {total//(1024**3)} GB | Python {sys.version.split()[0]}")
    need = {
        "bot.py": "~/workspace/crypto-signal-bot/bot.py",
        "crypto.db": "~/workspace/tools/state/crypto.db",
        "draft bring-the-humans": "~/workspace/makefun/bring-humans-draft",
        "entri token-radar": "~/workspace/makefun/token-radar-entry",
        "entri threejs": "~/workspace/makefun/threejs-entry",
    }
    for name, p in need.items():
        e = os.path.exists(os.path.expanduser(p))
        print(f"[{'OK' if e else '-'}] {name}: {'ada' if e else 'belum ada'}")
    print("\nCatatan: token/kunci tidak pernah ditampilkan di sini.")

if __name__ == "__main__":
    main()
