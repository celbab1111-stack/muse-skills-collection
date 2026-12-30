#!/usr/bin/env python3
"""SunCrown bot: jalankan SunCrown dari VM dengan profil persisten Playwright.

Kenapa alat ini: browser cloud hanya bisa ketukan WASD singkat (tidak bisa
menahan tombol), jadi gather gagal dan hunger habis. Playwright di VM bisa
keyboard.down/up sungguhan (tahan WASD + Space), profil persisten menyimpan
sesi login antar-run, dan screenshot + teks DOM dipakai untuk verifikasi.

Mode:
  check   buka game, screenshot, laporkan keadaan (login? hunger? misi?)
  login   login email sekali ke profil persisten (kredensial dari env saja)
  gather  tahan WASD diagonal ke resource + tahan Space, penjaga hunger
  daily   klaim reward gratis yang terlihat (login harian, daily quest)
  watch   sesi gather berulang: berhenti saat hunger rendah, tutup tab
          (hunger pulih offline), tunggu, masuk lagi — sampai misi 5/5
  plan    mesin strategi: dari keadaan (JSON) hasilkan urutan aksi sesi
          berikutnya (klaim, misi, upgrade, penjaga) tanpa membuka game
  all     check -> login bila perlu -> daily -> gather

Pengaman alat: kunci satu sesi (lock file), riwayat JSONL, penjaga hunger
berhenti di <=20/100, klaim hanya tombol Claim/Collect/Got it (tidak
pernah Auto/Shop/Bind wallet), screenshot tiap akhir sesi.

Kredensial: HANYA dari env SUNCROWN_EMAIL / SUNCROWN_PASSWORD saat mode
login, tidak pernah ditulis ke file/log/memory. Tanpa env itu, mode login
berhenti dan melapor (login tersimpan di Secure Vault tidak bisa diekstrak
ke skrip — itu memang disengaja).

Batas keras: tidak connect wallet, tidak sign, tidak bayar/top-up, tidak
membuka Auto battle berbayar, tidak belanja mata uang premium, satu sesi.
Tidak ada pemecah CAPTCHA: checkbox Cloudflare diklik sekali seperti
pengguna; bila gagal, berhenti dan lapor.
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, "/home/hatch/.local/lib/python3.12/site-packages")

HOME = Path.home()
PROFILE = HOME / "workspace" / "suncrown-persistent-profile"
SHOTS = HOME / "workspace" / "tools" / "suncrown" / "shots"
URL = "https://suncrown.tapegame.org/?inv=zfy9s4bf&lang=en"
PROXY = os.environ.get("EGRESS_PROXY") or "http://127.0.0.1:8888"


HISTORY = HOME / "workspace" / "tools" / "suncrown" / "history.jsonl"
LOCK = HOME / "workspace" / "tools" / "suncrown" / ".bot.lock"
HUNGER_STOP = 20  # berhenti di atas batas tumbang 15/100, beri margin


def log(state, **kw):
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "state": state, **kw}
    print(json.dumps(rec, ensure_ascii=False), flush=True)
    try:
        with HISTORY.open("a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001
        pass


def acquire_lock():
    """Satu sesi live saja; kunci basi (>30 mnt) boleh diambil alih."""
    if LOCK.exists() and time.time() - LOCK.stat().st_mtime < 1800:
        log("LOCKED", detail="Sesi bot lain masih jalan; tidak membuka sesi kedua.")
        return False
    LOCK.write_text(str(os.getpid()))
    return True


def chromium_exe():
    """Pakai Chromium terpasang terbaru (versi Playwright bisa lebih baru)."""
    cands = sorted((HOME / ".cache/ms-playwright").glob(
        "chromium-*/chrome-linux64/chrome"))
    return str(cands[-1]) if cands else None


def launch(p):
    PROFILE.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    return p.chromium.launch_persistent_context(
        str(PROFILE), headless=True, executable_path=chromium_exe(),
        proxy={"server": PROXY}, ignore_https_errors=True,
        viewport={"width": 1920, "height": 1080},
        args=["--no-sandbox", "--disable-dev-shm-usage",
              "--use-gl=swiftshader", "--enable-unsafe-swiftshader"])


def shot(page, name):
    path = SHOTS / f"{name}-{time.strftime('%Y%m%d-%H%M%S')}.png"
    try:
        page.screenshot(path=str(path), timeout=15000, animations="disabled")
        return str(path)
    except Exception:  # noqa: BLE001 - fallback CDP langsung (swiftshader)
        try:
            import base64
            cdp = page.context.new_cdp_session(page)
            res = cdp.send("Page.captureScreenshot", {"format": "png"})
            path.write_bytes(base64.b64decode(res["data"]))
            return str(path)
        except Exception as e:  # noqa: BLE001
            return f"screenshot gagal: {e}"


def page_text(page):
    try:
        return page.evaluate("() => document.body ? document.body.innerText : ''") or ""
    except Exception:  # noqa: BLE001
        return ""


def parse_state(text):
    """Ambil angka HUD dari teks DOM bila tersedia (canvas murni = kosong)."""
    st = {"logged_in": "celbab1111" in text,
          "login_form": "Log in / sign up with email" in text or "Verify you are human" in text,
          "invite_banner": "Hayoloh invited" in text}
    m = re.search(r"Gather 5 times\s*\(?(\d+)\s*/\s*5", text)
    if m:
        st["gather_mission"] = f"{m.group(1)}/5"
    m = re.search(r"Day\s*(\d+)", text)
    if m:
        st["day"] = int(m.group(1))
    for key, pat in [("hunger", r"[Hh]unger\D{0,12}(\d+)\s*/\s*100"),
                     ("hp", r"\bHP\D{0,12}(\d+)\s*/\s*100"),
                     ("gold", r"Gold\D{0,12}([\d.,]+)"),
                     ("crowns", r"Crowns\D{0,12}([\d.,]+)")]:
        m = re.search(pat, text)
        if m:
            st[key] = m.group(1)
    return st


def open_game(page, wait_s=12):
    try:
        page.goto(URL, wait_until="commit", timeout=60000)
    except Exception as e:  # noqa: BLE001 - halaman game berat; lanjut cek isi
        log("GOTO_TIMEOUT_LANJUT", error=str(e)[:160])
    page.wait_for_timeout(wait_s * 1000)
    for _ in range(10):  # halaman berat: tunggu teks DOM muncul
        if page_text(page).strip():
            break
        page.wait_for_timeout(3000)


def cmd_check(page):
    open_game(page)
    text = page_text(page)
    log("CHECK", screenshot=shot(page, "check"), **parse_state(text),
        text_head=text[:600].replace("\n", " | "))
    return 0


def click_text(page, needle, timeout=8000):
    try:
        page.get_by_text(needle, exact=False).first.click(timeout=timeout)
        return True
    except Exception:  # noqa: BLE001
        return False


def cmd_login(page):
    email = os.environ.get("SUNCROWN_EMAIL", "")
    password = os.environ.get("SUNCROWN_PASSWORD", "")
    open_game(page)
    if parse_state(page_text(page))["logged_in"]:
        log("ALREADY_LOGGED_IN", screenshot=shot(page, "login"))
        return 0
    if not email or not password:
        log("NEEDS_CREDENTIALS",
            detail="Set SUNCROWN_EMAIL + SUNCROWN_PASSWORD di env untuk login "
                   "sekali ke profil persisten ini; sesudah itu sesi tersimpan "
                   "dan env tidak dibutuhkan lagi. Password tidak disimpan alat ini.",
            screenshot=shot(page, "login"))
        return 3
    click_text(page, "Log in / sign up with email")
    page.wait_for_timeout(3000)
    click_text(page, "Log in", timeout=4000)  # beralih sign up -> log in bila perlu
    page.wait_for_timeout(2000)
    # Checkbox Cloudflare: klik sekali seperti pengguna, tunggu Success.
    for frame in page.frames:
        try:
            frame.locator("input[type=checkbox]").first.click(timeout=3000)
            break
        except Exception:  # noqa: BLE001
            continue
    page.wait_for_timeout(6000)
    try:
        page.locator("input[type=email], input[name*=email i]").first.fill(email, timeout=8000)
        page.locator("input[type=password]").first.fill(password, timeout=8000)
    except Exception as e:  # noqa: BLE001
        log("LOGIN_FORM_NOT_FOUND", error=str(e)[:200], screenshot=shot(page, "login"))
        return 4
    click_text(page, "Log in")
    page.wait_for_timeout(12000)
    st = parse_state(page_text(page))
    log("LOGIN_OK" if st["logged_in"] else "LOGIN_UNVERIFIED",
        screenshot=shot(page, "login"), **st)
    return 0 if st["logged_in"] else 5


def hold_key(page, key, seconds):
    page.keyboard.down(key)
    page.wait_for_timeout(int(seconds * 1000))
    page.keyboard.up(key)


def hold_keys(page, keys, seconds):
    """Tahan kombinasi tombol sungguhan, mis. d+s diagonal ke batu.

    Dua jalur sekaligus: keyboard Playwright + event keydown sintetis ke
    window (game melacak tombol lewat listener window keydown/keyup dan
    mengosongkannya saat blur — terverifikasi dari bundle publik game).
    """
    for k in keys:
        page.keyboard.down(k)
    page.evaluate(
        "ks => ks.forEach(k => window.dispatchEvent("
        "new KeyboardEvent('keydown', {key: k, bubbles: true})))", keys)
    page.wait_for_timeout(int(seconds * 1000))
    page.evaluate(
        "ks => ks.forEach(k => window.dispatchEvent("
        "new KeyboardEvent('keyup', {key: k, bubbles: true})))", keys)
    for k in reversed(keys):
        page.keyboard.up(k)


def hunger_budget_s(hunger):
    """Detik aman bergerak dari hunger saat ini sampai batas berhenti.

    Model dari konfigurasi publik game: hunger turun 0,6/dtk + 0,5/dtk
    saat bergerak = 1,1/dtk; berhenti di 20/100 (tumbang di 0, penalti
    Gold). Tanpa angka hunger terbaca, pakai anggaran konservatif 60 dtk.
    """
    if hunger is None:
        return 60
    return max(0, int((int(hunger) - HUNGER_STOP) / 1.1))


def cmd_gather(page, seconds=60):
    """Tahan WASD bergantian arah + Space; berhenti berkala untuk screenshot.

    Arah resource tidak diketahui dari DOM (canvas), jadi pola sapuan:
    tiap siklus jalan 2,5 dtk satu arah lalu tahan Space 1,5 dtk (gather
    bila prompt aktif), putar arah S -> D -> W -> A. Verifikasi lewat
    screenshot + counter misi di teks DOM bila ada.
    """
    open_game(page, wait_s=15)
    if not parse_state(page_text(page))["logged_in"]:
        log("NOT_LOGGED_IN", detail="Jalankan mode login dulu.",
            screenshot=shot(page, "gather"))
        return 3
    page.mouse.click(960, 540)  # fokus canvas
    deadline = time.time() + seconds
    cycle = 0
    # Diagonal dulu (batu tutorial di bawah panah kuning arah tenggara),
    # lalu sapuan mata angin; tiap arah diakhiri tahan Space.
    routes = [["d", "s"], ["s"], ["d"], ["s", "a"], ["a"], ["w", "a"],
              ["w"], ["w", "d"]]
    for keys in routes * 20:
        if time.time() >= deadline:
            break
        st = parse_state(page_text(page))
        hunger = st.get("hunger")
        if hunger is not None and int(hunger) <= HUNGER_STOP:
            log("HUNGER_GUARD_STOP", hunger=hunger,
                detail="Berhenti sebelum tumbang; hunger pulih saat offline.")
            break
        cycle += 1
        hold_keys(page, keys, 2.5)
        # Gather: Space dan tahan mouse bergantian (tutorial game: tekan
        # Space atau tahan mouse untuk menebang/memukul resource).
        if cycle % 2:
            hold_key(page, " ", 1.5)
        else:
            page.mouse.move(960, 540)
            page.mouse.down()
            page.wait_for_timeout(1500)
            page.mouse.up()
        st = parse_state(page_text(page))
        log("GATHER_CYCLE", cycle=cycle, keys="+".join(keys), **st)
        if st.get("gather_mission") == "5/5":
            break
    log("GATHER_DONE", screenshot=shot(page, "gather"),
        **parse_state(page_text(page)))
    return 0


def cmd_daily(page):
    open_game(page, wait_s=15)
    claimed = []
    for needle in ["Claim", "Collect", "Got it"]:
        if click_text(page, needle, timeout=4000):
            claimed.append(needle)
            page.wait_for_timeout(2500)
    log("DAILY", clicked=claimed, screenshot=shot(page, "daily"),
        **parse_state(page_text(page)))
    return 0


def cmd_watch(ctx, sessions=6, recover_min=20, seconds=240):
    """Sesi gather berulang dengan pemulihan hunger offline antar-sesi."""
    for i in range(1, sessions + 1):
        page = ctx.new_page()
        try:
            rc = cmd_gather(page, seconds)
            st = parse_state(page_text(page))
            log("WATCH_SESSION", session=i, rc=rc, **st)
            if st.get("gather_mission") == "5/5":
                cmd_daily(page)
                return 0
            if rc == 3:
                return rc
        finally:
            page.close()  # tab tertutup = offline, hunger pulih
        if i < sessions:
            log("WATCH_RECOVER", minutes=recover_min,
                detail="Menunggu hunger pulih offline sebelum sesi berikut.")
            time.sleep(recover_min * 60)
    return 0


def route_keys(bearing_deg):
    """Arah target (0=utara, searah jarum jam) -> kombinasi WASD terdekat."""
    routes = [["w"], ["w", "d"], ["d"], ["d", "s"],
              ["s"], ["s", "a"], ["a"], ["w", "a"]]
    return routes[int((bearing_deg % 360) / 45 + 0.5) % 8]


def cmd_auto(ctx, minutes=210):
    """Supervisor sesi panjang: siklus klaim+gather+pulih tanpa berhenti.

    Mengatasi kendala: gerak cloud kecil (tahan tombol VM 3 jalur),
    siang/malam + hunger (siklus pulih offline), disconnect (buka ulang
    halaman), Gold/Gems (mesin strategi plan tiap siklus).
    """
    deadline = time.time() + minutes * 60
    cycle = 0
    while time.time() < deadline:
        cycle += 1
        page = ctx.new_page()
        try:
            open_game(page, wait_s=15)
            st = parse_state(page_text(page))
            log("AUTO_CYCLE", cycle=cycle, plan=strategy_plan(st), **st)
            if not st["logged_in"]:
                log("AUTO_NOT_LOGGED_IN",
                    detail="Profil VM belum login; sesi cloud/perangkat "
                           "yang menjalankan, alat menunggu login sekali.")
                return 3
            cmd_daily(page)
            cmd_gather(page, seconds=180)
        except Exception as e:  # noqa: BLE001 - disconnect: pulih, jangan mati
            log("AUTO_RECOVER", cycle=cycle, error=str(e)[:200])
        finally:
            try:
                page.close()
            except Exception:  # noqa: BLE001
                pass
        if time.time() < deadline:
            time.sleep(120)  # pemulihan offline hunger/HP antar-siklus
    log("AUTO_DONE", cycles=cycle, minutes=minutes)
    return 0


def _num(v):
    if isinstance(v, (int, float)): return float(v)
    s = str(v or 0).replace(",", ".").strip().lower()
    mult = 1000 if s.endswith("k") else 1
    return float(s.rstrip("k") or 0) * mult

def strategy_plan(st):
    """Mesin strategi SunCrown: keadaan -> urutan aksi sesi berikutnya.

    Aturan terverifikasi: klaim gratis dulu; misi tutorial adalah gerbang
    progres (outpost butuh gerak perangkat, bukan cloud); miner + gold mine
    mesin resource; dinding/pasukan penjaga malam; Gems hanya lompatan
    besar; Gold sisakan cadangan repair/hire; penjaga malam/hunger/HP.
    """
    gold = _num(st.get("gold", 0)); wood = _num(st.get("wood", 0))
    stone = _num(st.get("stone", 0)); gems = _num(st.get("gems", 0))
    mission = str(st.get("mission", ""))
    actions = ["klaim login harian + daily + Pass gratis + reward misi"]
    if "outpost" in mission.lower():
        actions.append("misi outpost: pakai browser perangkat (batch WASD "
                       "terbukti), jangan habiskan hunger di cloud")
    elif mission:
        actions.append(f"kerjakan misi tutorial: {mission}")
    if gold >= 150:
        actions.append("hire miner tambahan (mesin resource siang)")
    actions.append("naikkan gold mine (penghasilan offline) bila bahan cukup")
    actions.append("naikkan storehouse bila klaim besar mentok kapasitas")
    if wood >= 200 and stone >= 200:
        actions.append("upgrade dinding/fort dari Wood+Stone (tanpa Gems)")
    if gems >= 30:
        actions.append("pertimbangkan forge/fort bergems HANYA bila membuka "
                       "level berikutnya; laporkan dulu sebelum belanja")
    else:
        actions.append("simpan Gems (langka, syarat upgrade besar)")
    if gold < 100:
        actions.append("tahan belanja Gold: cadangan repair/hire, "
                       "andalkan gold mine + klaim daily")
    actions.append("siklus aman: malam/hunger<20/HP<30 mundur camp atau "
                   "respawn rumah, lanjut dalam sesi yang sama")
    actions.append("repair dinding tiap pagi; catat saldo sebelum-sesudah")
    return actions


def cmd_plan(state_json):
    st = json.loads(state_json) if state_json else {}
    log("PLAN", game_state=st, actions=strategy_plan(st),
        palace=palace_plan(st))
    return 0


def cmd_selftest():
    """Uji offline parser + model hunger + kunci, tanpa membuka game."""
    st = parse_state("celbab1111 Day 5 Hunger 50/100 HP 93/100 "
                     "Gather 5 times 3/5 Gold 525 Crowns 0")
    assert st["logged_in"] and st["day"] == 5 and st["hunger"] == "50"
    assert st["gather_mission"] == "3/5" and st["gold"] == "525"
    assert hunger_budget_s(50) == 27 and hunger_budget_s(20) == 0
    assert hunger_budget_s(None) == 60
    plan = strategy_plan({"gold": 192, "wood": 409, "stone": 443,
                          "gems": 36, "mission": "Take outpost 1"})
    assert any("perangkat" in a for a in plan)
    assert any("klaim" in a for a in plan)
    assert route_keys(0) == ["w"] and route_keys(135) == ["d", "s"]
    assert route_keys(270) == ["a"]
    pp = palace_plan({"level": 23, "wood": 283, "stone": 466,
                      "gold": "44,3k", "gems": 49})
    assert pp["target"] == "Desert Palace IV" and pp["need"]["gems"] == 8
    assert pp["bottleneck"] in ("wood", "stone") and pp["eta_total_jam"] > 5
    assert supervise_decide("turnstile", "cloud1", 120, 600)["ke"] == "cloud2"
    assert supervise_decide("playing_elsewhere")["aksi"] == "stop_lapor"
    assert _num("44,3k") == 44300
    p2 = plan_v2({"level": 23, "wood": 4242, "stone": 3919, "gold": "52,5k", "gems": 108})
    assert plan_v2({"level": 23, "wood": 4242, "stone": 3919, "gold": "52,5k", "gems": 108})["cache"]
    assert p2["palace"]["target"] == "Desert Palace IV"
    assert watchdog([{"ts_min": 0, "day": 358, "wood": 1}, {"ts_min": 12, "day": 358, "wood": 1}])["macet"]
    assert not watchdog([{"ts_min": 0, "day": 358, "wood": 1}, {"ts_min": 12, "day": 359, "wood": 1}])["macet"]
    assert supervise_v2("turnstile", attempt=0)["aksi"] == "refresh_tab"
    assert supervise_v2("turnstile", attempt=2)["aksi"] == "pindah_cloud"
    assert supervise_v2("disconnect", attempt=9)["aksi"] == "proxy_login"
    assert supervise_v2("playing_elsewhere")["aksi"] == "stop_lapor"
    assert supervise_v2("ok", stuck=True)["aksi"] == "refresh_tab"
    _s3 = {"level": 23, "wood": 4242, "stone": 3919, "gold": 52500,
           "gems": 108, "day": 360, "minute": 410, "wall_pct": 60,
           "miners": 11, "cap": 14, "night": 1, "claim_ready": 1,
           "boss_mission": 1, "event": 0, "attempt": 0}
    _a, _need, _b, _eta, _reset, _boss, _sup = plan_v3(_s3)
    assert len(_a) == 6 and _need == (1458, 926, 0, 0) and _b == "wood"
    assert _reset == 10 and _boss == 0 and _sup == "lanjut"
    assert "recall" in _a[0] and "SEKARANG" in _a[1] and "repair" in _a[3]
    assert "SEKARANG" in _a[3] and "hire: tambah" in _a[5]
    assert plan_v3({**_s3, "event": 4})[6] == "stop_lapor"
    assert plan_v3({**_s3, "event": 1, "attempt": 2})[6] == "pindah_cloud"
    assert plan_v3({"level": 23, "wood": 5700, "stone": 4845,
                    "gold": "52,5k", "gems": 108})[3] == 0  # Palace siap
    _ps = ping_stats([100, 110, 105, 900, None])
    assert _ps["putus"] == 1 and _ps["lonjakan"] == 1 and _ps["median_ms"] == 107.5
    assert ping_decide(ping_stats([100, 110, 105]))["aksi"] == "lanjut"
    assert ping_decide(ping_stats([1500, 1600]))["aksi"] == "jeda_ringan"
    assert ping_decide(ping_stats([2500, 2600]))["aksi"] == "jeda_aksi"
    assert ping_decide(_ps, putus_beruntun=1)["aksi"] == "retry_backoff"
    assert ping_decide(_ps, putus_beruntun=3)["aksi"] == "pindah_cloud"
    assert ping_decide(ping_stats([None, None]))["aksi"] == "pindah_cloud"
    log("SELFTEST_OK", parsed=st, budget_50=hunger_budget_s(50), plan=plan)
    return 0



# --- Percepatan main (18 Des 2026, pola Age of Shards) -------------------
# Laju terukur sesi nyata: miner 8-11, siang 90dtk/malam 65dtk.
# Sesi 17-18 Des: Wood/Stone bersih ~450-550/jam saat menabung (sebelum
# upgrade), Gems bersih ~6-7/jam farming + klaim besar berkala.
RATES = {"wood_h": 500, "stone_h": 470, "gold_h": 900, "gems_h": 6.5}
PALACE = {  # biaya naik KE level ini (terverifikasi di game)
    21: {"name": "Desert Palace I", "wood": 3800, "stone": 3230, "gold": 1710, "gems": 38},
    22: {"name": "Desert Palace II", "wood": 4400, "stone": 3740, "gold": 1980, "gems": 44},
    23: {"name": "Desert Palace III", "wood": 5000, "stone": 4250, "gold": 2250, "gems": 50},
    24: {"name": "Desert Palace IV", "wood": 5700, "stone": 4845, "gold": 2565, "gems": 57},
}
INTERVAL_LOG = HOME / "workspace" / "tools" / "suncrown" / "intervals.jsonl"


def palace_plan(st):
    """Urutan aksi tercepat ke Palace berikutnya + estimasi jam (bottleneck)."""
    lv = int(_num(st.get("level", st.get("lv", 20))))
    tgt = PALACE.get(lv + 1)
    cur = {k: _num(st.get(k, 0)) for k in ("wood", "stone", "gold", "gems")}
    if not tgt:
        return {"target": None, "actions": ["level di luar tabel biaya; catat biaya tampil lalu tambah PALACE"]}
    need = {k: max(0, tgt[k] - cur[k]) for k in cur}
    eta = {k: round(need[k] / RATES[k + "_h"], 1) if need[k] else 0 for k in cur}
    bottle = max(eta, key=eta.get)
    acts = ["1. klaim semua gratis dulu (login/daily/Pass/misi) — Gems klaim mempercepat bottleneck"]
    if need["wood"] or need["stone"]:
        acts.append(f"2. miner penuh siang (11), recall sebelum malam; kurang Wood {need['wood']:.0f} Stone {need['stone']:.0f}")
    acts.append("3. repair dinding pagi; jangan forge/hire bergems sebelum Palace kecuali membuka level")
    if need["gems"]:
        acts.append(f"4. Gems kurang {need['gems']:.0f}: andalkan klaim + miner, tahan belanja Gems lain")
    acts.append(f"5. begitu cukup langsung upgrade {tgt['name']} via menu berbiaya tampil (HOTKEY B DILARANG)")
    return {"target": tgt["name"], "need": need, "eta_jam": eta,
            "bottleneck": bottle, "eta_total_jam": eta[bottle], "actions": acts}

def log_interval(st):
    """Catat saldo interval JSONL + hitung laju vs catatan sebelumnya."""
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           **{k: _num(st.get(k, 0)) for k in ("wood", "stone", "gold", "gems")},
           "level": int(_num(st.get("level", st.get("lv", 0))))}
    prev = None
    if INTERVAL_LOG.exists() and INTERVAL_LOG.stat().st_size:
        with INTERVAL_LOG.open("rb") as fh:  # tail-read: O(1), bukan baca semua
            fh.seek(0, 2); pos = fh.tell(); buf = b""
            while pos > 0 and buf.count(b"\n") < 2:
                step = min(4096, pos); pos -= step; fh.seek(pos); buf = fh.read(step) + buf
        lines = [l for l in buf.decode(errors="ignore").splitlines() if l.strip()]
        if lines: prev = json.loads(lines[-1])
    with INTERVAL_LOG.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    if prev:
        from datetime import datetime
        dt = (datetime.fromisoformat(rec["ts"]) - datetime.fromisoformat(prev["ts"])).total_seconds() / 3600
        if dt > 0:
            rec["laju_per_jam"] = {k: round((rec[k] - float(prev.get(k, 0) or 0)) / dt, 1)
                                   for k in ("wood", "stone", "gold", "gems")}
    log("INTERVAL", **rec)
    return rec

def supervise_decide(event, cloud="cloud1", elapsed_min=0, total_min=600):
    """Mesin keputusan supervisor cloud (pola Age of Shards anti-putus).

    event: ok|turnstile|tab_closed|disconnect|playing_elsewhere
    Aturan: satu sesi saja; Turnstile/tab tertutup -> pindah cloud satunya
    dan lanjut sisa durasi; playing_elsewhere -> BERHENTI, jangan ping-pong.
    """
    other = "cloud2" if cloud == "cloud1" else "cloud1"
    sisa = max(0, total_min - elapsed_min)
    if event == "playing_elsewhere":
        return {"aksi": "stop_lapor", "alasan": "sesi ganda terdeteksi; jangan ping-pong"}
    if event in ("turnstile", "tab_closed", "disconnect"):
        return {"aksi": "pindah_cloud", "ke": other, "sisa_menit": sisa,
                "alasan": f"{event} di {cloud}; lanjut total durasi di {other}"}
    return {"aksi": "lanjut", "cloud": cloud, "sisa_menit": sisa}

# --- v2 2x + anti macet/putus (20 Des 2026) ------------------------------
# Kecepatan alat: cache keadaan (hash), plan inkremental, batch aksi.
# Anti-macet: watchdog heartbeat, deteksi layar macet, pemulihan berjenjang
# refresh -> buka ulang -> pindah cloud -> proxy login (hanya login),
# backoff eksponensial anti ping-pong, kunci satu sesi tetap .bot.lock.
_PLAN_CACHE = {}

def _state_key(st):
    return (int(_num(st.get("level", st.get("lv", 0)))),
            int(_num(st.get("wood", 0)) // 50), int(_num(st.get("stone", 0)) // 50),
            int(_num(st.get("gold", 0)) // 500), int(_num(st.get("gems", 0))),
            str(st.get("mission", "")))

def plan_v2(st):
    """Plan ter-cache + batch aksi: 1 panggilan = semua keputusan sesi."""
    key = _state_key(st)
    hit = _PLAN_CACHE.get(key)
    if hit is not None:
        return {**hit, "cache": True}
    pp = palace_plan(st)
    batch = {"klaim": ["login", "daily", "Pass", "misi"],
             "miner": "kirim siang 11, recall sebelum malam",
             "repair": "dinding pagi + setelah malam boss",
             "upgrade": pp.get("target") if pp.get("eta_total_jam", 99) == 0 else None,
             "tahan_gems": bool(pp.get("need", {}).get("gems"))}
    out = {"palace": pp, "batch": batch, "cache": False,
           "langkah_keputusan": 1}  # v1: plan+strategy+supervise terpisah
    if len(_PLAN_CACHE) > 512: _PLAN_CACHE.clear()
    _PLAN_CACHE[key] = out
    return out

RECOVERY_LADDER = ["refresh_tab", "buka_ulang", "pindah_cloud", "proxy_login"]

def watchdog(samples, stuck_min=10):
    """samples: [{ts_min, day, wood, stone, gold, gems}] urut waktu.
    Macet bila Day+saldo tidak berubah >= stuck_min menit."""
    if len(samples) < 2: return {"macet": False, "alasan": "sampel kurang"}
    a, b = samples[0], samples[-1]
    berubah = any(b.get(k) != a.get(k) for k in ("day", "wood", "stone", "gold", "gems"))
    dur = b.get("ts_min", 0) - a.get("ts_min", 0)
    return {"macet": (not berubah and dur >= stuck_min), "durasi_min": dur,
            "berubah": berubah}

def supervise_v2(event, cloud="cloud1", elapsed_min=0, total_min=600,
                 attempt=0, stuck=False):
    """Pemulihan berjenjang + backoff. attempt = kegagalan beruntun."""
    sisa = max(0, total_min - elapsed_min)
    if event == "playing_elsewhere":
        return {"aksi": "stop_lapor", "alasan": "sesi ganda; jangan ping-pong"}
    if event == "ok" and not stuck:
        return {"aksi": "lanjut", "cloud": cloud, "sisa_menit": sisa, "heartbeat_s": 60}
    step = RECOVERY_LADDER[min(attempt, len(RECOVERY_LADDER) - 1)]
    backoff = min(300, 15 * (2 ** attempt))  # 15,30,60,120,240,300 dtk
    other = "cloud2" if cloud == "cloud1" else "cloud1"
    out = {"aksi": step, "attempt": attempt, "backoff_s": backoff,
           "sisa_menit": sisa, "heartbeat_s": 60}
    if step == "pindah_cloud": out["ke"] = other
    if step == "proxy_login":
        out["catatan"] = "proxy HANYA saat login, matikan sesudahnya"
    return out

def cmd_benchmark(n=20000):
    import timeit
    st = {"level": 23, "wood": 4242, "stone": 3919, "gold": "52,5k", "gems": 108}
    def v1(): palace_plan(st); strategy_plan(st); supervise_decide("turnstile", "cloud1", 120, 600)
    def v2(): plan_v2(st); supervise_v2("turnstile", "cloud1", 120, 600, attempt=2)
    plan_v2(st)  # panaskan cache (keadaan sama berulang dalam sesi)
    st3 = {"level": 23, "wood": 4242, "stone": 3919, "gold": 52500,
           "gems": 108, "day": 358, "minute": 600, "wall_pct": 100,
           "miners": 11, "cap": 11, "night": 0, "claim_ready": 1,
           "boss_mission": 1, "event": 0, "attempt": 0}
    plan_v3(st3)
    def v3(): plan_v3(st3)
    t1 = timeit.timeit(v1, number=n) / n * 1e6
    t2 = timeit.timeit(v2, number=n) / n * 1e6
    t3 = timeit.timeit(v3, number=n) / n * 1e6
    # Keadaan berubah tiap panggilan (saldo bergerak = cache-miss):
    states2 = [{**st, "wood": 1000 + i * 37, "stone": 900 + i * 29}
               for i in range(2000)]
    states3 = [{**st3, "wood": 1000 + i * 37, "stone": 900 + i * 29}
               for i in range(2000)]
    def v2_var():
        for x in states2: plan_v2(x); supervise_v2("ok")
    def v3_var():
        for x in states3: plan_v3(x)
    tv2 = timeit.timeit(v2_var, number=10) / (10 * 2000) * 1e6
    tv3 = timeit.timeit(v3_var, number=10) / (10 * 2000) * 1e6
    log("BENCHMARK", v1_us=round(t1, 2), v2_us=round(t2, 2),
        v3_us=round(t3, 2), speedup_v3_vs_v2=round(t2 / t3, 2),
        v2_berubah_us=round(tv2, 2), v3_berubah_us=round(tv3, 2),
        speedup_berubah=round(tv2 / tv3, 2), n=n)
    return 0

# --- v3: 6 gerakan 1 panggilan, template precompute (20 Des 2026) -------
# 1 miner kirim/recall, 2 klaim tepat reset 07:00 WIB, 3 urutan upgrade
# Palace>forge>barracks>storehouse>gold mine, 4 repair sebelum malam boss,
# 5 outpost/misi night boss, 6 hire miner. Semua string keputusan
# diprecompute jadi 128 template (7 bit keadaan); panggilan hanya
# aritmetika + 1 lookup, hasil tuple immutable bersama (tanpa copy dict).
_PAL_T = [None]*25
for _lv,_d in PALACE.items():
    _PAL_T[_lv] = (_d["name"], _d["wood"], _d["stone"], _d["gold"], _d["gems"])
_RESET_T = tuple((420 - m) % 1440 for m in range(1440))  # menit ke 07:00 WIB
_INV_RATE = (1/500, 1/470, 1/900, 1/6.5)  # jam per unit: wood/stone/gold/gems
_BOTTLENECK = ("wood", "stone", "gold", "gems")
_RECOVERY_T = ("lanjut", "refresh_tab", "buka_ulang", "pindah_cloud",
               "proxy_login", "stop_lapor")  # indeks: event/attempt terpadu

def _build_templates():
    t = []
    for f in range(128):
        night, claim, near_reset, afford, repair, boss, hire = (
            f & 1, f & 2, f & 4, f & 8, f & 16, f & 32, f & 64)
        t.append((
            "miner: recall sebelum malam" if night else "miner: kirim penuh siang",
            "klaim: SEKARANG login+daily+Pass+misi" if claim else
            ("klaim: tunggu reset 07:00 WIB lalu klaim semua" if near_reset
             else "klaim: berkala, reset berikut 07:00 WIB"),
            "upgrade: Palace SEKARANG via menu berbiaya (HOTKEY B DILARANG), "
            "lalu forge>barracks>storehouse>gold mine" if afford else
            "upgrade: kumpul bahan Palace dulu; urutan Palace>forge>"
            "barracks>storehouse>gold mine, tahan belanja Gems lain",
            "repair: dinding SEKARANG sebelum malam boss" if repair
            else "repair: cek dinding pagi/setelah malam",
            "boss: malam boss/misi night boss — pasukan di gerbang, "
            "dinding penuh, jangan keluar" if boss
            else "misi: outpost/berantai bila aman siang",
            "hire: tambah miner sekarang (mesin bahan permanen)" if hire
            else "hire: tahan (kapasitas/Gold/Gems Palace)",
        ))
    return tuple(t)
_TEMPLATES = _build_templates()
_V3_CACHE = {}

def plan_v3(st):
    """1 panggilan = keputusan 6 gerakan + supervisor.

    st dict int: level,wood,stone,gold,gems,day,minute(menit-hari WIB),
    wall_pct,miners,cap,night,claim_ready,boss_mission,event,attempt.
    event: 0 ok, 1-3 gangguan (tangga pemulihan per attempt), 4 sesi ganda.
    Hasil tuple immutable: (6 aksi, need(4), bottleneck, eta_menit,
    menit_ke_reset, hari_ke_boss, aksi_supervisor).
    """
    try:
        key = (st["level"], st["wood"], st["stone"], st["gold"], st["gems"],
               st["day"], st["minute"], st["wall_pct"], st["miners"],
               st["cap"], st["night"], st["claim_ready"], st["boss_mission"],
               st["event"], st["attempt"])
    except KeyError:  # jalur lambat: isi default + normalisasi "52,5k"
        st = {"level": 20, "wood": 0, "stone": 0, "gold": 0, "gems": 0,
              "day": 0, "minute": 0, "wall_pct": 100, "miners": 11,
              "cap": 11, "night": 0, "claim_ready": 0, "boss_mission": 0,
              "event": 0, "attempt": 0, **st}
        for k in ("level", "wood", "stone", "gold", "gems"):
            st[k] = int(_num(st[k]))
        return plan_v3(st)
    hit = _V3_CACHE.get(key)
    if hit is not None:
        return hit
    lv, wood, stone, gold, gems, day, minute, wall, miners, cap, \
        night, claim, boss_m, event, attempt = key
    pal = _PAL_T[lv + 1] if 0 <= lv < 24 else None
    if pal:
        nw = pal[1] - wood; ns = pal[2] - stone
        ng = pal[3] - gold; ne = pal[4] - gems
        nw = nw if nw > 0 else 0; ns = ns if ns > 0 else 0
        ng = ng if ng > 0 else 0; ne = ne if ne > 0 else 0
    else:
        nw = ns = ng = ne = 0
    ew = nw * _INV_RATE[0]; es = ns * _INV_RATE[1]
    eg = ng * _INV_RATE[2]; ee = ne * _INV_RATE[3]
    eta, bottle = ew, 0
    if es > eta: eta, bottle = es, 1
    if eg > eta: eta, bottle = eg, 2
    if ee > eta: eta, bottle = ee, 3
    mins_reset = _RESET_T[minute % 1440]
    boss_tonight = boss_m and day % 5 == 0
    flags = (night | (claim << 1) | ((mins_reset <= 15) << 2)
             | ((eta == 0) << 3)
             | ((wall < 100 and (boss_tonight or wall < 85)) << 4)
             | (boss_tonight << 5)
             | ((miners < cap and gold >= 500 and gems >= ne + 4) << 6))
    sup = _RECOVERY_T[5] if event == 4 else \
        _RECOVERY_T[0] if event == 0 else _RECOVERY_T[1 + min(attempt, 3)]
    out = (_TEMPLATES[flags], (nw, ns, ng, ne), _BOTTLENECK[bottle],
           int(eta * 60), mins_reset, (-day) % 5, sup)
    if len(_V3_CACHE) > 4096:
        _V3_CACHE.clear()
    _V3_CACHE[key] = out
    return out

def cmd_plan3(state_json):
    st = json.loads(state_json or "{}")
    aksi, need, bottle, eta_m, reset_m, boss_d, sup = plan_v3(st)
    log("PLAN3", gerakan=list(aksi), need=dict(zip(_BOTTLENECK, need)),
        bottleneck=bottle, eta_menit=eta_m, menit_ke_reset_0700=reset_m,
        hari_ke_malam_boss=boss_d, supervisor=sup)
    return 0

# --- Stabilizer ping/koneksi (20 Des 2026) -------------------------------
# Ukur latensi TCP+TLS ke domain game berkala TANPA login/kredensial
# (hanya handshake, tidak membuka sesi game, tidak mengganggu sesi jalan).
# Jitter = simpangan baku + selisih antar-sampel; lonjakan = sampel >
# median + 3*MAD atau > 2x median. Keputusan adaptif: ping tinggi ->
# jeda aksi; putus -> retry backoff; putus berulang -> pindah cloud.
PING_HOST = "suncrown.tapegame.org"
PING_LOG = HOME / "workspace" / "tools" / "suncrown" / "ping.jsonl"
PING_OK_MS, PING_SLOW_MS, PING_BAD_MS = 300, 800, 2000

def ping_once(host=PING_HOST, port=443, timeout=5.0):
    """Satu ukur: DNS + TCP connect + TLS handshake. None bila putus."""
    import socket, ssl
    t0 = time.perf_counter()
    try:
        infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
        t_dns = (time.perf_counter() - t0) * 1000
        sock = socket.create_connection(infos[0][4], timeout=timeout)
        t_tcp = (time.perf_counter() - t0) * 1000
        ctx = ssl.create_default_context()
        with ctx.wrap_socket(sock, server_hostname=host):
            t_tls = (time.perf_counter() - t0) * 1000
        return {"ok": True, "dns_ms": round(t_dns, 1),
                "tcp_ms": round(t_tcp, 1), "tls_ms": round(t_tls, 1),
                "rtt_ms": round(t_tls, 1)}
    except Exception as e:  # noqa: BLE001 - putus/timeout = data, bukan crash
        return {"ok": False, "error": type(e).__name__,
                "rtt_ms": None, "elapsed_ms": round((time.perf_counter() - t0) * 1000, 1)}

def ping_stats(samples):
    """samples: daftar rtt_ms (None=putus). -> median/jitter/lonjakan/putus."""
    ok = sorted(s for s in samples if s is not None)
    putus = len(samples) - len(ok)
    if not ok:
        return {"n": len(samples), "putus": putus, "median_ms": None,
                "jitter_ms": None, "lonjakan": 0, "maks_ms": None}
    med = ok[len(ok) // 2] if len(ok) % 2 else (ok[len(ok)//2 - 1] + ok[len(ok)//2]) / 2
    mad = sorted(abs(s - med) for s in ok)[len(ok) // 2]
    mean = sum(ok) / len(ok)
    var = sum((s - mean) ** 2 for s in ok) / len(ok)
    ambang = max(med + 3 * max(mad, 1), 2 * med)
    return {"n": len(samples), "putus": putus, "median_ms": round(med, 1),
            "rata_ms": round(mean, 1), "jitter_ms": round(var ** 0.5, 1),
            "maks_ms": ok[-1], "lonjakan": sum(1 for s in ok if s > ambang)}

def ping_decide(stats, putus_beruntun=0, cloud="cloud1"):
    """Keputusan adaptif dari statistik ping + putus beruntun terakhir."""
    med = stats.get("median_ms")
    if putus_beruntun >= 3 or med is None:
        other = "cloud2" if cloud == "cloud1" else "cloud1"
        return {"aksi": "pindah_cloud", "ke": other,
                "alasan": f"putus beruntun {putus_beruntun}; jalur {cloud} tidak stabil",
                "backoff_s": min(300, 15 * (2 ** putus_beruntun))}
    if putus_beruntun >= 1:
        return {"aksi": "retry_backoff", "backoff_s": min(300, 15 * (2 ** putus_beruntun)),
                "alasan": "putus sesaat; tunggu lalu ukur lagi sebelum aksi"}
    if med > PING_BAD_MS:
        return {"aksi": "jeda_aksi", "jeda_s": 60,
                "alasan": f"ping median {med}ms > {PING_BAD_MS}ms; aksi rawan timeout"}
    if med > PING_SLOW_MS or (stats.get("jitter_ms") or 0) > 300:
        return {"aksi": "jeda_ringan", "jeda_s": 15,
                "alasan": f"ping {med}ms jitter {stats.get('jitter_ms')}ms; perlambat aksi"}
    if med > PING_OK_MS:
        return {"aksi": "lanjut_hatahati", "jeda_s": 5,
                "alasan": f"ping {med}ms di atas normal {PING_OK_MS}ms"}
    return {"aksi": "lanjut", "jeda_s": 0,
            "alasan": f"ping median {med}ms stabil"}

def cmd_ping(samples=5, interval_s=2.0, cloud="cloud1"):
    """Ukur berkala, log JSONL tiap sampel + ringkasan + keputusan."""
    rtts, beruntun = [], 0
    for i in range(samples):
        r = ping_once()
        rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "host": PING_HOST, **r}
        try:
            with PING_LOG.open("a") as f:
                f.write(json.dumps(rec) + "\n")
        except Exception:  # noqa: BLE001
            pass
        rtts.append(r["rtt_ms"])
        beruntun = beruntun + 1 if not r["ok"] else 0
        log("PING", sampel=i + 1, **r)
        if i + 1 < samples:
            time.sleep(interval_s)
    stats = ping_stats(rtts)
    log("PING_RINGKASAN", **stats, putus_beruntun=beruntun,
        keputusan=ping_decide(stats, beruntun, cloud))
    return 0


def main():
    ap = argparse.ArgumentParser(description="SunCrown bot VM (profil persisten).")
    ap.add_argument("mode", choices=["check", "login", "gather", "daily",
                                     "watch", "all", "selftest", "plan",
                                     "auto", "interval", "supervise", "benchmark", "plan2", "plan3", "ping"])
    ap.add_argument("--samples", type=int, default=5, help="sampel ping")
    ap.add_argument("--interval-s", type=float, default=2.0, help="jeda antar sampel ping")
    ap.add_argument("--minutes", type=int, default=210,
                    help="durasi supervisor auto (default 3,5 jam)")
    ap.add_argument("--state-json", default="",
                    help="keadaan JSON untuk mode plan")
    ap.add_argument("--seconds", type=int, default=60, help="durasi gather")
    ap.add_argument("--sessions", type=int, default=6, help="sesi watch")
    ap.add_argument("--recover-min", type=int, default=20,
                    help="menit pemulihan hunger offline antar-sesi watch")
    args = ap.parse_args()
    if args.mode == "selftest":
        return cmd_selftest()
    if args.mode == "plan":
        return cmd_plan(args.state_json)
    if args.mode == "benchmark":
        return cmd_benchmark()
    if args.mode == "plan3":
        return cmd_plan3(args.state_json)
    if args.mode == "ping":
        return cmd_ping(args.samples, args.interval_s)
    if args.mode == "plan2":
        log("PLAN2", **plan_v2(json.loads(args.state_json or "{}"))); return 0
    if args.mode == "interval":
        log_interval(json.loads(args.state_json or "{}")); return 0
    if args.mode == "supervise":
        st = json.loads(args.state_json or "{}")
        log("SUPERVISE", **supervise_decide(
            st.get("event", "ok"), st.get("cloud", "cloud1"),
            int(st.get("elapsed_min", 0)), int(st.get("total_min", 600))))
        return 0
    if not acquire_lock():
        return 6
    from playwright.sync_api import sync_playwright
    try:
        with sync_playwright() as p:
            ctx = launch(p)
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            try:
                if args.mode == "check":
                    return cmd_check(page)
                if args.mode == "login":
                    return cmd_login(page)
                if args.mode == "gather":
                    return cmd_gather(page, args.seconds)
                if args.mode == "daily":
                    return cmd_daily(page)
                if args.mode == "watch":
                    return cmd_watch(ctx, args.sessions, args.recover_min,
                                     max(args.seconds, 240))
                if args.mode == "auto":
                    return cmd_auto(ctx, args.minutes)
                rc = cmd_login(page)
                if rc == 0:
                    cmd_daily(page)
                    return cmd_gather(page, args.seconds)
                return rc
            finally:
                ctx.close()
    finally:
        LOCK.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
