#!/usr/bin/env python3
"""Alat bukti screenshot pr.social untuk tugas MAX manual (Join MAX Channel).
Profil MAX persisten VM (login sekali dengan kode user, sesi tersimpan) ->
buka channel max.ru/<nama> -> join bila belum anggota -> screenshot PNG asli.
Pengaman: tidak pernah leave, tidak kirim pesan, tidak klik wallet/bayar.
Perintah:
  max_proof.py login <nomor>   mulai login, berhenti di langkah kode
  max_proof.py kode <6digit>   masukkan kode, verifikasi login
  max_proof.py <channel> --join  join + screenshot bukti
"""
import argparse, json, os, subprocess, sys, time
from pathlib import Path
PROFILE = os.path.expanduser("~/workspace/max-persistent-profile")
RELAY = "http://127.0.0.1:8888"
SHOTS = Path(__file__).parent / "shots"
BAD = ["wallet","connect","pay","buy","deposit","leave","delete","block","logout"]
def busy():
    r = subprocess.run(["pgrep","-f","user-data-dir=/home/hatch/workspace/max-persistent-profil[e]"],
                       capture_output=True, text=True)
    for pid in r.stdout.split():
        try: comm = Path(f"/proc/{pid}/comm").read_text().strip().lower()
        except OSError: continue
        if "chrom" in comm or "headless" in comm: return True
    return False
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("target")
    ap.add_argument("arg", nargs="?", default=None)
    ap.add_argument("--join", action="store_true"); ap.add_argument("--wait-free", type=int, default=600)
    a = ap.parse_args(); SHOTS.mkdir(exist_ok=True)
    waited=0
    while busy() and waited < a.wait_free: time.sleep(10); waited+=10
    if busy(): print(json.dumps({"ok":False,"error":"profil MAX masih dipakai"})); return 4
    if not os.environ.get("DISPLAY") and not os.environ.get("MAX_PROOF_XVFB"):
        env=dict(os.environ, MAX_PROOF_XVFB="1")
        return subprocess.run(["xvfb-run","-a",sys.executable,__file__]+sys.argv[1:],env=env).returncode
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(PROFILE, headless=False,
            proxy={"server":RELAY}, ignore_https_errors=True,
            viewport={"width":1100,"height":850}, args=["--no-sandbox"])
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        if a.target == "login":
            page.goto("https://web.max.ru/", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(25000)
            txt = page.inner_text("body")[:2000]
            print(json.dumps({"ok":True,"step":"login-page","text":txt},ensure_ascii=False))
            for label in ["Later"]:
                try:
                    b=page.get_by_text(label,exact=False).first
                    if b.is_visible(): b.click(); page.wait_for_timeout(8000); break
                except Exception: pass
            try:
                page.mouse.click(550,722); page.wait_for_timeout(6000)
            except Exception: pass
            print(json.dumps({"ok":True,"step":"phone-page","text":page.inner_text("body")[:2000]},ensure_ascii=False),flush=True)
            page.screenshot(path=str(SHOTS/"max-phone-page.png"))
            # pilih negara Indonesia +62
            try:
                page.mouse.click(420,392); page.wait_for_timeout(4000)
                page.screenshot(path=str(SHOTS/"max-country.png"))
                print(json.dumps({"ok":True,"step":"country","text":page.inner_text("body")[:3000]},ensure_ascii=False),flush=True)
                try:
                    page.mouse.click(550,455); page.keyboard.type("Indonesia"); page.wait_for_timeout(3000)
                    b=page.get_by_text("Indonesia",exact=True).first
                    if b.is_visible(): b.click(); page.wait_for_timeout(3000)
                except Exception as e:
                    print(json.dumps({"ok":False,"step":"country-search","error":str(e)}),flush=True)
                print(json.dumps({"ok":True,"step":"country-picked","text":page.inner_text("body")[:500]},ensure_ascii=False),flush=True)
            except Exception as e:
                print(json.dumps({"ok":False,"step":"country","error":str(e)}),flush=True)
            # isi nomor bila kolom ada
            nomor = (a.arg or "").lstrip("0")
            for sel in ["input[type=tel]","input[inputmode=tel]","input"]:
                try:
                    el = page.query_selector(sel)
                    if el: el.click(); el.fill(nomor); break
                except Exception: pass
            page.wait_for_timeout(1000)
            for label in ["Continue","Next","Log in","Sign in"]:
                try:
                    b = page.get_by_text(label, exact=False).first
                    if b.is_visible(): b.click(); break
                except Exception: pass
            page.wait_for_timeout(30000)
            print(json.dumps({"ok":True,"step":"after-number","text":page.inner_text("body")[:2000]},ensure_ascii=False))
            page.screenshot(path=str(SHOTS/"max-login-step.png"))
            ctx.close(); return 0
        if a.target == "qr":
            page.goto("https://web.max.ru/", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(25000)
            for label in ["Later"]:
                try:
                    b=page.get_by_text(label,exact=False).first
                    if b.is_visible(): b.click(); page.wait_for_timeout(5000)
                except Exception: pass
            page.mouse.move(550,340); page.wait_for_timeout(2000); page.mouse.click(550,340); page.wait_for_timeout(3000)
            page.screenshot(path=str(SHOTS/"max-qr.png"))
            print(json.dumps({"ok":True,"step":"qr-ready","shot":str(SHOTS/"max-qr.png")}),flush=True)
            for i in range(120):
                page.wait_for_timeout(5000)
                txt=page.inner_text("body")[:2000]
                if "Breoun" in txt or ("Chats" in txt and "QR" not in txt):
                    print(json.dumps({"ok":True,"step":"qr-login","text":txt},ensure_ascii=False),flush=True)
                    page.screenshot(path=str(SHOTS/"max-after-qr.png")); break
            else:
                print(json.dumps({"ok":False,"step":"qr-timeout"}),flush=True)
            ctx.close(); return 0
        if a.target == "kode":
            page.goto("https://web.max.ru/", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(4000)
            inputs = page.query_selector_all("input")
            kode = a.arg or ""
            if len(inputs) >= 6:
                for i,ch in enumerate(kode[:6]): inputs[i].fill(ch)
            elif inputs:
                inputs[0].fill(kode)
            page.wait_for_timeout(6000)
            txt = page.inner_text("body")[:2000]
            print(json.dumps({"ok":"Breoun" in txt or "Chats" in txt,"step":"after-code","text":txt},ensure_ascii=False))
            page.screenshot(path=str(SHOTS/"max-after-code.png"))
            ctx.close(); return 0
        # join channel: deep link web.max.ru/<nama> langsung membuka channel di aplikasi
        # (terverifikasi 30 Des: landing max.ru + Search global tidak membuka channel).
        # Python wajib scrapling-venv (playwright): ~/workspace/tools/scrapling-venv/bin/python
        t=a.target.strip('/'); name = t if t.startswith("join/") else t.split('/')[-1]
        page.goto(f"https://web.max.ru/{name}", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(20000)
        for label in ["Later"]:
            try:
                b = page.get_by_text(label, exact=False).first
                if b.is_visible(): b.click(); page.wait_for_timeout(3000)
            except Exception: pass
        joined = False
        if a.join:
            for label in ["Request to join","Join","Accept","Subscribe","Follow","Присоединиться","Подписаться","Вступить"]:
                try:
                    b = page.get_by_text(label, exact=True).first
                    if b.is_visible() and not any(x in label.lower() for x in BAD):
                        b.click(); joined=True; page.wait_for_timeout(5000); break
                except Exception: pass
        page.wait_for_timeout(3000)
        out = SHOTS / f"max-{a.target.strip('/').split('/')[-1]}.png"
        page.screenshot(path=str(out))
        print(json.dumps({"ok":True,"joined_clicked":joined,"shot":str(out),
                          "text":page.inner_text("body")[:2000]},ensure_ascii=False))
        ctx.close(); return 0
if __name__=="__main__": sys.exit(main())
