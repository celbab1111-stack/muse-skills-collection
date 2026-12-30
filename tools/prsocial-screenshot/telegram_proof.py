#!/usr/bin/env python3
"""Alat bukti screenshot pr.social untuk tugas Telegram manual.

Jalur: profil Telegram persisten VM (login tersimpan @SIGMA393) -> buka channel
-> join bila belum anggota -> screenshot full viewport yang menunjukkan
keanggotaan + username -> simpan PNG -> file siap diunggah ke pr.social
lewat browser task (files) atau set_input_files.

Pengaman: tidak pernah leave grup/channel, tidak kirim pesan, tidak klik
wallet/bayar/deposit. Menunggu profil bebas (satu sesi saja).
"""
import argparse, json, os, subprocess, sys, time
from pathlib import Path

PROFILE = os.path.expanduser("~/workspace/telegram-persistent-profile")
RELAY = "http://127.0.0.1:8888"
SHOTS = Path(__file__).parent / "shots"
BAD = ["wallet", "connect", "pay", "buy", "deposit", "leave", "delete", "block"]


def profile_busy():
    # Hanya proses browser sungguhan yang dihitung. Skrip penunggu (bash)
    # yang cmdline-nya memuat string profil ini pernah membuat cek ini
    # selalu "sibuk" (27 Des 2026, waiter Portal Games) -> deadlock.
    r = subprocess.run(["pgrep", "-f",
                        "user-data-dir=/home/hatch/workspace/telegram-persistent-profil[e]"],
                       capture_output=True, text=True)
    for pid in r.stdout.split():
        try:
            comm = Path(f"/proc/{pid}/comm").read_text().strip().lower()
        except OSError:
            continue
        if "chrom" in comm or "headless" in comm:
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("username", help="username channel/grup tanpa @, mis. prsocial_community")
    ap.add_argument("--join", action="store_true", help="klik Join/Subscribe bila belum anggota")
    ap.add_argument("--start-bot", action="store_true", help="klik tombol START bot setelah chat terbuka")
    ap.add_argument("--start-param", default=None,
                    help="param ?start= dari tautan tugas; dibuka via t.me agar param terbawa")
    ap.add_argument("--post", type=int, default=None,
                    help="id postingan tugas view-post (t.me/<username>/<id>); dibuka langsung via K")
    ap.add_argument("--wait-free", type=int, default=600)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    SHOTS.mkdir(exist_ok=True)
    out = Path(a.out) if a.out else SHOTS / f"telegram-{a.username}.png"

    waited = 0
    while profile_busy() and waited < a.wait_free:
        time.sleep(10); waited += 10
    if profile_busy():
        print(json.dumps({"ok": False, "error": "profil Telegram masih dipakai proses lain"}))
        return 4

    # Telegram Web blank di headless shell; wajib headed via Xvfb (terverifikasi 18 Des 2026)
    if not os.environ.get("DISPLAY") and not os.environ.get("TG_PROOF_XVFB"):
        env = dict(os.environ, TG_PROOF_XVFB="1")
        r = subprocess.run(["xvfb-run", "-a", sys.executable, __file__] + sys.argv[1:], env=env)
        return r.returncode
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        # Antre ulang bila proses lain merebut profil di antara cek-bebas dan
        # launch (terjadi 18 Des 15:55 WIB vs CapsGame) — jangan crash.
        ctx = None
        waited = 0
        while ctx is None:
            try:
                ctx = p.chromium.launch_persistent_context(
                    PROFILE, headless=False, proxy={"server": RELAY},
                    ignore_https_errors=True, viewport={"width": 1100, "height": 850},
                    args=["--no-sandbox"])
            except Exception as e:
                if "existing browser session" not in str(e) and "already in use" not in str(e):
                    raise
                if waited >= a.wait_free:
                    print(json.dumps({"ok": False,
                                      "error": "profil Telegram masih dipakai proses lain"}))
                    return 4
                time.sleep(15); waited += 15
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        for attempt in range(4):
            page.goto("https://web.telegram.org/a/",
                      wait_until="domcontentloaded", timeout=60000)
            for _ in range(12):
                page.wait_for_timeout(2500)
                t = page.evaluate("document.body ? document.body.innerText : ''")
                if len(t) > 200:
                    break
            try:
                if page.locator("input[placeholder*='Search'], input[placeholder*='Cari']").first.is_visible(timeout=2000):
                    break
            except Exception:
                pass
            page.wait_for_timeout(5000)
        # Param ?start= tugas dikirim sebagai "/start <param>" di chat bot
        # (halaman t.me hanya membuka handler tg://, tidak masuk Telegram Web —
        # terverifikasi 18 Des 16:0x WIB). Chat dibuka lewat pencarian di bawah.
        via_tme = False
        # Jalur langsung versi K: hash @username membuka chat bot; klik hasil
        # pencarian versi A terbukti tidak membuka chat (18 Des 15:11 & 16:15 WIB).
        if a.start_bot or a.join or a.post:
            try:
                for _attempt in range(3):
                    page.goto(f"https://web.telegram.org/k/#@{a.username}",
                              wait_until="domcontentloaded", timeout=60000)
                    for _ in range(8):
                        page.wait_for_timeout(3000)
                        t = page.evaluate("document.body ? document.body.innerText : ''")
                        has_input = page.locator(".input-message-input").count() > 0
                        lines = {ln.strip() for ln in t.splitlines()}
                        if (has_input or lines & {"JOIN", "Join Channel", "Join Group",
                                                  "Subscribe", "Mute", "Unmute"}) \
                                and "Global Search" not in t \
                                and "Waiting for network" not in t:
                            via_tme = True
                            break
                    if via_tme:
                        break
                    page.wait_for_timeout(5000)
            except Exception as e:
                print(json.dumps({"warn": f"jalur K langsung gagal: {e}"}))
        # Cari channel lewat kotak pencarian (lewati bila chat sudah terbuka)
        try:
            if via_tme:
                raise RuntimeError("chat sudah terbuka via K")
            box = page.locator("input[placeholder*='Search'], input[placeholder*='Cari']").first
            # fill() kadang terhapus re-render aplikasi (18 Des 16:12 WIB: kotak
            # pencarian kosong, daftar Recent) — ketik via keyboard + verifikasi.
            for _try in range(3):
                box.click(timeout=5000)
                page.wait_for_timeout(1000)
                page.keyboard.press("Control+a")
                page.keyboard.type(a.username, delay=60)
                page.wait_for_timeout(1500)
                try:
                    if a.username.lower() in box.input_value(timeout=2000).lower():
                        break
                except Exception:
                    pass
            for _ in range(10):
                page.wait_for_timeout(3000)
                t = page.evaluate("document.body ? document.body.innerText : ''")
                if a.username.lower() in t.lower() and "chats" in t.lower() and len(t) > 300:
                    break
            pass  # tab Channels mengosongkan pencarian, jangan diklik
            # klik hasil yang memuat username/nama channel
            clicked = False
            # klik hasil pencarian persis @username (bot/channel/grup)
            try:
                clicked = bool(page.evaluate("""(uname) => {
                  const els = [...document.querySelectorAll('*')].filter(
                    e => e.children.length === 0 &&
                         (e.textContent || '').trim().startsWith('@' + uname));
                  if (!els.length) return false;
                  let el = els[0];
                  for (let i = 0; i < 6 && el; i++) {
                    const r = el.getBoundingClientRect();
                    if (r.width > 150 && r.height >= 40 && r.height < 120) {
                      el.click();
                      return true;
                    }
                    el = el.parentElement;
                  }
                  els[0].click();
                  return true;
                }""", a.username))
                if clicked:
                    page.wait_for_timeout(4000)
                    # masih di pencarian = klik gagal membuka chat
                    t = page.evaluate("document.body ? document.body.innerText : ''")
                    if "Global Search" in t:
                        # klik teks @username persis via locator (klik JS/coordinat
                        # terbukti gagal membuka chat bot 18 Des 15:11 WIB)
                        try:
                            loc = page.get_by_text("@" + a.username, exact=False).first
                            loc.click(timeout=5000)
                        except Exception:
                            page.mouse.click(180, 235)
                        page.wait_for_timeout(4000)
            except Exception:
                pass
            for name in ([] if clicked else ["PR social Community", "PR.SOCIAL Community", "prsocialcommunity"]):
                try:
                    cand = page.get_by_text(name, exact=False).first
                    if cand.is_visible(timeout=3000):
                        cand.click(timeout=5000)
                        page.wait_for_timeout(4000)
                        t = page.evaluate("document.body ? document.body.innerText : ''")
                        if "Join Channel" in t or "Mute" in t or "Unmute" in t:
                            clicked = True
                            break
                except Exception:
                    continue
            if not clicked:
                page.keyboard.press("Enter")
            page.wait_for_timeout(5000)
        except Exception as e:
            if not via_tme:
                print(json.dumps({"warn": f"pencarian gagal: {e}"}))
        text = page.evaluate("document.body ? document.body.innerText : ''")
        if "Log in to Telegram" in text or "scan" in text.lower()[:2000] and "QR" in text:
            page.screenshot(path=str(out))
            print(json.dumps({"ok": False, "error": "sesi Telegram tidak aktif (QR login)", "shot": str(out)}))
            ctx.close(); return 2
        # Cari tombol Join/Subscribe/Gabung
        joined_click = False
        if a.join:
            for label in ["Join Channel", "Join Group", "Subscribe", "JOIN", "Join", "Gabung", "Bergabung"]:
                try:
                    btn = page.get_by_text(label, exact=True).last
                    if btn.is_visible(timeout=1500):
                        if any(b in label.lower() for b in BAD):
                            continue
                        btn.click(timeout=5000); joined_click = True
                        page.wait_for_timeout(4000)
                        break
                except Exception:
                    continue
            if not joined_click:
                # Tombol JOIN versi K adalah bar biru selebar panel chat di
                # bawah; klik koordinatnya bila locator teks tidak kena.
                t = page.evaluate("document.body ? document.body.innerText : ''")
                if "JOIN" in {ln.strip() for ln in t.splitlines()}:
                    page.mouse.click(700, 815)
                    page.wait_for_timeout(5000)
                    t = page.evaluate("document.body ? document.body.innerText : ''")
                    joined_click = "JOIN" not in {ln.strip() for ln in t.splitlines()}
        started_click = False
        if a.start_bot and a.start_param:
            # Kirim /start <param> persis dari tautan tugas agar referral tercatat.
            # Hanya bila chat benar-benar terbuka (bukan layar Global Search).
            t = page.evaluate("document.body ? document.body.innerText : ''")
            try:
                if "Global Search" in t:
                    raise RuntimeError("chat belum terbuka (masih Global Search)")
                box = page.locator(
                    ".input-message-input, div[contenteditable='true'], textarea, "
                    "input[placeholder*='Message'], input[placeholder*='Pesan']").last
                box.click(timeout=5000, force=True)
                page.keyboard.type(f"/start {a.start_param}")
                page.keyboard.press("Enter")
                started_click = True
                page.wait_for_timeout(6000)
            except Exception as e:
                print(json.dumps({"warn": f"kirim /start param gagal: {e}"}))
        if a.start_bot and not started_click:
            for label in ["START", "Start", "Mulai", "/start"]:
                try:
                    btn = page.get_by_text(label, exact=True).last
                    if btn.is_visible(timeout=1500):
                        btn.click(); started_click = True
                        page.wait_for_timeout(5000)
                        break
                except Exception:
                    continue
        post_found = None
        if a.post:
            # Tugas view-post: cari bubble data-mid=<id post>, scroll ke atas
            # memuat riwayat lama sampai ketemu, lalu pusatkan di layar.
            print(json.dumps({"mids_visible": page.evaluate(
                "() => [...document.querySelectorAll('[data-mid]')].map(e => e.getAttribute('data-mid'))")}))
            print(json.dumps({"bubble_attrs": page.evaluate("""() =>
              [...document.querySelectorAll('.bubble')].slice(-6).map(e =>
                [...e.attributes].map(a => a.name + '=' + a.value).join(' '))""")}))
            for _scroll in range(30):
                post_found = bool(page.evaluate("""(mid) => {
                  const el = document.querySelector(`[data-mid="${mid}"]`);
                  if (!el) return false;
                  el.scrollIntoView({block: 'center'});
                  return true;
                }""", a.post))
                if post_found:
                    page.wait_for_timeout(2500)
                    break
                page.evaluate("""() => {
                  const c = document.querySelector('.bubbles-inner, .scrollable-y, .bubbles');
                  if (c) c.scrollTop = 0;
                }""")
                page.wait_for_timeout(2500)
            print(json.dumps({"post_id": a.post, "post_found": post_found}))
        text = page.evaluate("document.body ? document.body.innerText : ''")
        page.screenshot(path=str(out))
        result = {"ok": True, "channel": a.username, "join_clicked": joined_click,
                  "start_clicked": started_click, "via_tme": via_tme,
                  "shot": str(out), "bytes": out.stat().st_size,
                  "channel_visible": a.username.lower() in text.lower() or "pr.social" in text.lower(),
                  "mute_or_member_hint": any(k in text.lower() for k in
                      ["mute", "senyapkan", "unmute", "leave", "subscribers", "pelanggan"])}
        print(json.dumps(result, ensure_ascii=False))
        ctx.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
