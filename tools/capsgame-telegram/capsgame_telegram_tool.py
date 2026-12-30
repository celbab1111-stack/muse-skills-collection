#!/usr/bin/env python3
"""CapsGame Telegram tool — Daily Login claim via Telegram Web Mini App.

Built 17 Dec 2026 from three proven failures:
1. Wrong-app click: first "Open" in Telegram search belonged to a Recent
   app (Victors), not CapsGame. -> Click Open ONLY inside the CapsGame
   result container, after "CapsGame" actually appears in results.
2. JS element.click() did not launch the Mini App (stayed on search).
   -> Real mouse clicks at bounding-box centers, launch verified by
   iframe URL containing capsgame; wrong app = abort, zero clicks.
3. Stale VM proxy relay: play.capsgame.tg returned 000 through
   127.0.0.1:8888 while web.telegram.org returned 200; relay restart
   fixed it (000 -> 200). -> Preflight checks both domains through the
   relay and restarts the relay once if only the game domain fails.

Uses the SAVED Telegram login in the persistent VM profile (user order
17 Dec 2026: "Login tersimpan saja"). Never types phone/codes/passwords,
never copies the profile (duplicated auth key can kill the session).
One live session: --wait-free queues until the profile is free, then
grabs it immediately.

Modes:
  check     relay domains + profile busy/free (no browser launch)
  diagnose  open @CapsGameBot mini app, dump text/buttons/screenshots
  claim     diagnose + click ONLY the Daily Login Claim if a claimable
            day is on screen; verify by $GUM balance text before/after
Options:
  --wait-free [seconds]  wait for profile to free up (default claim: 2700)
Exit: 0 done (RESULT_STATE), 2 QR/login needed, 4 profile locked,
      5 relay still broken after restart.
"""
import json, os, re, subprocess, sys, time
from datetime import datetime

PROFILE = os.path.expanduser("~/workspace/telegram-persistent-profile")
OUT = os.path.join(PROFILE, "runs"); os.makedirs(OUT, exist_ok=True)
TAG = "capsgame-tg-tool"
RELAY = "http://127.0.0.1:8888"
RELAY_SCRIPT = os.path.expanduser("~/workspace/tools/vm_browser_proxy.py")
BAD = ["wallet", "connect", "pay", "buy", "deposit", "break", "pvp", "bet",
       "madness", "sell", "mint", "trade", "withdraw", "top up", "piggy"]


def curl_code(url):
    try:
        r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
                            "-x", RELAY, url, "--max-time", "12"],
                           capture_output=True, text=True, timeout=20)
        return r.stdout.strip() or "000"
    except Exception:
        return "000"


def restart_relay():
    subprocess.run(["pkill", "-f", "vm_browser_proxy[.]py"], capture_output=True)
    time.sleep(2)
    log = open(os.path.expanduser("~/workspace/tools/vm_browser_proxy.log"), "a")
    subprocess.Popen(["/usr/bin/python3", RELAY_SCRIPT], stdout=log,
                     stderr=subprocess.STDOUT, start_new_session=True)
    time.sleep(3)


def relay_preflight():
    game = curl_code("https://play.capsgame.tg/")
    ctrl = curl_code("https://web.telegram.org/a/")
    print(f"relay preflight: play.capsgame.tg={game} web.telegram.org={ctrl}", flush=True)
    if game == "000":
        print("relay dead/stale (game domain 000) -> restart relay", flush=True)
        restart_relay()
        game = curl_code("https://play.capsgame.tg/")
        ctrl = curl_code("https://web.telegram.org/a/")
        print(f"relay after restart: play.capsgame.tg={game} web.telegram.org={ctrl}", flush=True)
    return game, ctrl


def profile_busy():
    # Only a real Chromium process counts; other agents' shell commands
    # merely mentioning the profile path caused false busy + deadlock.
    r = subprocess.run(["pgrep", "-af",
                        "user-data-dir=/home/hatch/workspace/telegram-persistent-profil[e]"],
                       capture_output=True, text=True)
    for line in r.stdout.splitlines():
        cmd = line.split(" ", 1)[1] if " " in line else ""
        if "chrom" in cmd and "bash" not in cmd.split(" ")[0]:
            return True
    return False


def wait_free(seconds):
    deadline = time.time() + seconds
    while time.time() < deadline:
        if not profile_busy():
            print("profile free", flush=True); return True
        time.sleep(10)
    return not profile_busy()


def parse_balance(text):
    # header: SIGMA393 ... 10 936 (space-separated, no $GUM suffix)
    m = re.search(r"SIGMA393.{0,80}?(\d{1,3}(?:[ ,]\d{3})+)", text, re.S)
    if m:
        return int(m.group(1).replace(" ", "").replace(",", ""))
    m = [int(x.replace(" ", "").replace(",", ""))
         for x in re.findall(r"\b(\d{1,3}(?:[ ,]\d{3})+)\s*\$GUM", text)]
    m = [v for v in m if v < 1_000_000]
    return max(m) if m else None


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "claim"
    wait_s = 2700 if mode == "claim" else 0
    if "--wait-free" in sys.argv:
        i = sys.argv.index("--wait-free")
        wait_s = int(sys.argv[i + 1]) if i + 1 < len(sys.argv) and sys.argv[i + 1].isdigit() else 2700

    game, ctrl = relay_preflight()
    if mode == "check":
        print(json.dumps({"relay_game": game, "relay_control": ctrl,
                          "profile_busy": profile_busy()}))
        return 0
    if game == "000":
        print("RESULT_STATE RELAY_BROKEN"); return 5
    if wait_s and not wait_free(wait_s):
        print("RESULT_STATE PROFILE_BUSY_TIMEOUT"); return 4

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    result = {"stamp": stamp, "mode": mode, "clicked": []}
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try:
            ctx = p.chromium.launch_persistent_context(
                PROFILE, headless=os.environ.get("CAPSGAME_HEADED") != "1", proxy={"server": RELAY},
                ignore_https_errors=True, viewport={"width": 1100, "height": 850},
                args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
        except Exception as e:
            if any(x in str(e).lower() for x in ("lock", "already in use", "singleton")):
                print("RESULT_STATE PROFILE_LOCKED"); return 4
            raise
        page = ctx.pages[0] if ctx.pages else ctx.new_page()

        def shot(name):
            try: page.screenshot(path=os.path.join(OUT, f"{TAG}-{stamp}-{name}.png"))
            except Exception as e: print("shot", e)

        def body():
            try: return page.evaluate("() => document.body?document.body.innerText:''")
            except Exception: return ""

        def real_click_xy(x, y):
            page.mouse.move(x, y); page.wait_for_timeout(300)
            page.mouse.down(); page.wait_for_timeout(120); page.mouse.up()

        def frames_dump():
            out = []
            for fr in page.frames:
                if fr == page.main_frame: continue
                try: t = fr.evaluate("() => document.body?document.body.innerText:''")
                except Exception: t = ""
                out.append((fr, t))
            return out

        def app_frame():
            best = None
            for fr, t in frames_dump():
                if "capsgame" in fr.url.lower():
                    if best is None or len(t) > len(best[1]): best = (fr, t)
            return best

        def buttons(fr):
            try:
                return fr.evaluate("""() => [...document.querySelectorAll('button,[role=button],a,div')]
                  .map((b,i)=>{const r=b.getBoundingClientRect();
                    return {i,t:(b.innerText||'').trim().slice(0,120),x:r.x,y:r.y,w:r.width,h:r.height}})
                  .filter(x=>x.t && x.w>20 && x.h>14 && x.h<220)""")
            except Exception as e:
                print("buttons fail", e); return []

        page.goto("https://web.telegram.org/a/", timeout=60000, wait_until="domcontentloaded")
        page.wait_for_timeout(10000); shot("01-home")
        if "log in to telegram" in body().lower() and "qr code" in body().lower():
            print("RESULT_STATE QR_LOGIN_NEEDED"); ctx.close(); return 2

        # search and WAIT for CapsGame to appear (wrong-app lesson);
        # search is flaky (claim2 run: no result) -> retry with reload
        for attempt in range(3):
            # 29 Dec 2026: .first matched a hidden duplicate Search input
            # (visible Search box was on screen) -> pick the VISIBLE one,
            # waiting for it, with coordinate-click+typing fallback.
            s = None
            for _ in range(30):
                cands = page.get_by_placeholder("Search")
                for i in range(cands.count()):
                    if cands.nth(i).is_visible():
                        s = cands.nth(i); break
                if s is not None:
                    break
                page.wait_for_timeout(1000)
            if s is not None:
                s.click(timeout=10000); s.fill(""); page.wait_for_timeout(1000)
                s.fill("CapsGameBot")
            else:
                print("no visible Search input, coordinate fallback", flush=True)
                real_click_xy(200, 50); page.wait_for_timeout(1000)
                page.keyboard.type("CapsGameBot", delay=80)
            for _ in range(8):
                page.wait_for_timeout(5000)
                if "capsgame" in body().lower(): break
            if "capsgame" in body().lower():
                break
            print(f"search attempt {attempt} no CapsGame, reload", flush=True)
            page.reload(timeout=60000, wait_until="domcontentloaded")
            page.wait_for_timeout(10000)
        shot("02-search")
        print("SEARCH TEXT:\n", body()[:1500], flush=True)

        # locate Open button INSIDE CapsGame container, real mouse click
        box = page.evaluate("""() => {
          const els = [...document.querySelectorAll('div,a,li')];
          const hit = els.filter(e => /capsgame/i.test(e.innerText||'') &&
                                      (e.innerText||'').length < 300)
                         .sort((a,b)=>(a.innerText||'').length-(b.innerText||'').length)[0];
          if (!hit) return null;
          let node = hit;
          for (let d=0; d<6 && node; d++) {
            const btn = [...node.querySelectorAll('button')]
              .find(b => (b.innerText||'').trim().toLowerCase() === 'open');
            if (btn) { const r = btn.getBoundingClientRect();
                       return {x:r.x+r.width/2, y:r.y+r.height/2,
                               label:(hit.innerText||'').slice(0,80)}; }
            node = node.parentElement;
          }
          return null;
        }""")
        print("caps open box:", box, flush=True)
        launched = False
        if box:
            real_click_xy(box["x"], box["y"]); launched = True
            page.wait_for_timeout(4000)
            # CONFIRM dialog (open external page) — real click
            cf = page.evaluate("""() => {
              const b = [...document.querySelectorAll('button')]
                .find(b => /^confirm$/i.test((b.innerText||'').trim()));
              if (!b) return null; const r = b.getBoundingClientRect();
              return {x:r.x+r.width/2, y:r.y+r.height/2};
            }""")
            if cf:
                real_click_xy(cf["x"], cf["y"]); print("clicked CONFIRM", flush=True)

        if not launched:
            # fallback: open bot chat by real click on CapsGame row, then Play/Open
            row = page.evaluate("""() => {
              const els = [...document.querySelectorAll('div,a,li')];
              const hit = els.filter(e => /^capsgame/i.test((e.innerText||'').trim()) &&
                                          (e.innerText||'').length < 200)
                             .sort((a,b)=>(a.innerText||'').length-(b.innerText||'').length)[0];
              if (!hit) return null; const r = hit.getBoundingClientRect();
              return {x:r.x+Math.min(r.width/2,120), y:r.y+r.height/2};
            }""")
            print("bot row box:", row, flush=True)
            if row:
                real_click_xy(row["x"], row["y"]); page.wait_for_timeout(8000)
                shot("03-botchat"); print("BOTCHAT:\n", body()[-1500:], flush=True)
                for pat in ["play", "open app", "launch app", "open"]:
                    b = page.evaluate("""(pat) => {
                      const btn = [...document.querySelectorAll('button')]
                        .find(b => (b.innerText||'').trim().toLowerCase() === pat);
                      if (!btn) return null; const r = btn.getBoundingClientRect();
                      return {x:r.x+r.width/2, y:r.y+r.height/2};
                    }""", pat)
                    if b:
                        real_click_xy(b["x"], b["y"]); launched = True
                        print("launch click", pat, flush=True); break
                page.wait_for_timeout(4000)
                cf = page.evaluate("""() => {
                  const b = [...document.querySelectorAll('button')]
                    .find(b => /^confirm$/i.test((b.innerText||'').trim()));
                  if (!b) return null; const r = b.getBoundingClientRect();
                  return {x:r.x+r.width/2, y:r.y+r.height/2};
                }""")
                if cf:
                    real_click_xy(cf["x"], cf["y"]); print("clicked CONFIRM (chat)", flush=True)

        result["launched"] = launched
        af = None
        for w in range(24):
            page.wait_for_timeout(5000); shot(f"04-app-{w}")
            dump = frames_dump()
            print(f"wait {w} frames={[(f.url.split('#')[0][:70], len(t)) for f,t in dump]}", flush=True)
            af = app_frame()
            if af and (len(af[1]) > 100 or "sigma393" in af[1].lower()):
                break
            # wrong app opened? abort with zero clicks inside
            wrong = [f for f, t in dump if len(t) > 50 and "capsgame" not in f.url.lower()
                     and "telegram" not in f.url.lower()]
            if wrong and not af:
                result["state"] = "WRONG_APP_ABORT"
                result["app_url"] = wrong[0].url.split("#")[0]
                print("WRONG APP, abort:", result["app_url"], flush=True)
                shot("06-final"); ctx.close()
                print("RESULT_STATE", result["state"]); return 0

        if not af:
            result["state"] = "APP_NOT_FOUND"
            shot("06-final"); ctx.close()
            print("RESULT_STATE", result["state"]); return 0

        fr, t = af
        result["app_url"] = fr.url.split("#")[0]
        result["app_text_before"] = t[:8000]
        result["balance_before"] = parse_balance(t)
        print("APP TEXT BEFORE:\n", t[:4000], flush=True)
        print("balance_before:", result["balance_before"], flush=True)
        btns = buttons(fr)
        print("APP BUTTONS:", json.dumps(btns, ensure_ascii=False)[:4000], flush=True)
        result["buttons_before"] = btns

        def iframe_rect():
            return page.evaluate("""() => {
              const f = [...document.querySelectorAll('iframe')]
                .find(f => /capsgame/i.test(f.src||''));
              if (!f) return {x:0,y:0,w:420,h:720}; const r = f.getBoundingClientRect();
              return {x:r.x, y:r.y, w:r.width, h:r.height};
            }""")

        def try_daily_claim(fr, t, phase):
            low = t.lower()
            # strict: generic "daily $GUM reward" (Boss) must NOT count
            has_daily = ("daily login" in low or "advent" in low or
                         re.search(r"\bday\s*\d+\b.{0,40}(claim|reward|\$gum)", low, re.S) is not None)
            rect = iframe_rect()
            claims = [b for b in buttons(fr)
                      if re.search(r"\bclaim\b", b["t"], re.I)
                      and not any(x in b["t"].lower() for x in BAD)
                      and len(b["t"]) < 60
                      and b["y"] >= 0 and b["y"] + b["h"] <= rect["h"] + 5
                      and b["x"] >= 0 and b["x"] + b["w"] <= rect["w"] + 5]
            print(f"[{phase}] has_daily={has_daily} visible_claim_buttons={claims}", flush=True)
            if not has_daily or not claims:
                return False
            claims.sort(key=lambda b: (0 if b["t"].strip().lower() == "claim" else 1, -b["y"]))
            c = claims[0]
            print(f"[{phase}] real-click daily claim:", c, flush=True)
            real_click_xy(rect["x"] + c["x"] + c["w"] / 2, rect["y"] + c["y"] + c["h"] / 2)
            result["clicked"].append(c["t"])
            page.wait_for_timeout(7000); shot(f"05-claim-{phase}")
            return True

        claimed = False
        if mode == "claim":
            claimed = try_daily_claim(fr, t, "home")
            if not claimed:
                rect = iframe_rect()
                entry = [b for b in buttons(fr)
                         if ("daily login" in b["t"].lower() or "advent" in b["t"].lower())
                         and not any(x in b["t"].lower() for x in BAD) and len(b["t"]) < 80
                         and b["y"] >= 0 and b["y"] + b["h"] <= rect["h"] + 5]
                print("daily entry candidates:", entry, flush=True)
                if entry:
                    c = entry[0]
                    off = page.evaluate("""() => {
                      const f = [...document.querySelectorAll('iframe')]
                        .find(f => /capsgame/i.test(f.src||''));
                      if (!f) return {x:0,y:0}; const r = f.getBoundingClientRect();
                      return {x:r.x, y:r.y};
                    }""")
                    real_click_xy(off["x"] + c["x"] + c["w"] / 2, off["y"] + c["y"] + c["h"] / 2)
                    result["clicked"].append("entry:" + c["t"])
                    page.wait_for_timeout(7000); shot("05-entry")
                    af2 = app_frame()
                    if af2:
                        fr, t = af2
                        print("APP TEXT AFTER ENTRY:\n", t[:4000], flush=True)
                        claimed = try_daily_claim(fr, t, "panel")
            if not claimed:
                # Daily Login may live under Quests tab; open it read-only
                rect = iframe_rect()
                q = [b for b in buttons(fr) if b["t"].strip().lower() == "quests"
                     and b["y"] >= 0 and b["y"] + b["h"] <= rect["h"] + 5]
                print("quests nav candidates:", q, flush=True)
                if q:
                    c = q[0]
                    off = page.evaluate("""() => {
                      const f = [...document.querySelectorAll('iframe')]
                        .find(f => /capsgame/i.test(f.src||''));
                      if (!f) return {x:0,y:0}; const r = f.getBoundingClientRect();
                      return {x:r.x, y:r.y};
                    }""")
                    real_click_xy(off["x"] + c["x"] + c["w"] / 2, off["y"] + c["y"] + c["h"] / 2)
                    result["clicked"].append("nav:Quests")
                    page.wait_for_timeout(8000); shot("05-quests")
                    afq = app_frame()
                    if afq:
                        fr, tq = afq
                        print("QUESTS TEXT:\n", tq[:6000], flush=True)
                        print("QUESTS BUTTONS:", json.dumps(buttons(fr), ensure_ascii=False)[:4000], flush=True)
                        result["quests_text"] = tq[:8000]
                        claimed = try_daily_claim(fr, tq, "quests")


        if mode == "claims":
            # user order 17 Dec 23:50: try BOTH milestone claims and
            # tutorial/level claims, verify by balance at the end
            def nav(label):
                rect = iframe_rect()
                q = [b for b in buttons(fr) if b["t"].strip().lower() == label.lower()
                     and b["y"] >= 0 and b["y"] + b["h"] <= rect["h"] + 5]
                if not q:
                    print(f"nav {label} not found", flush=True); return False
                c = q[0]
                real_click_xy(rect["x"] + c["x"] + c["w"] / 2, rect["y"] + c["y"] + c["h"] / 2)
                result["clicked"].append("nav:" + label)
                page.wait_for_timeout(8000)
                return True

            def click_visible_claim(match, phase):
                rect = iframe_rect()
                cands = [b for b in buttons(fr)
                         if re.search(match, b["t"], re.I)
                         and not any(x in b["t"].lower() for x in BAD)
                         and b["y"] >= 0 and b["y"] + b["h"] <= rect["h"] + 5
                         and b["x"] >= 0 and b["x"] + b["w"] <= rect["w"] + 5]
                print(f"[{phase}] candidates:", cands, flush=True)
                if not cands:
                    return False
                cands.sort(key=lambda b: (b["w"] * b["h"]))
                c = cands[-1]
                real_click_xy(rect["x"] + c["x"] + c["w"] / 2, rect["y"] + c["y"] + c["h"] / 2)
                result["clicked"].append(phase + ":" + c["t"].replace("\n", " "))
                page.wait_for_timeout(7000); shot(f"05-{phase}")
                afx = app_frame()
                if afx:
                    print(f"[{phase}] text after:\n", afx[1][:2500], flush=True)
                return True

            if nav("Quests"):
                shot("05-quests")
                afq = app_frame()
                if afq:
                    fr, tq = afq
                    print("QUESTS TEXT:\n", tq[:4000], flush=True)
                for amt, phase in [(r"claim\s*1[ ]500", "milestone-1500"),
                                   (r"claim\s*2[ ]000", "milestone-2000"),
                                   (r"claim\s*x1", "milestone-pack")]:
                    click_visible_claim(amt, phase)
                # tutorial / level claims: scroll quests panel searching,
                # then Weekly and Global tabs (tutorial likely Global)
                for tab in [None, "Weekly", "Global"]:
                    if tab:
                        rect0 = iframe_rect()
                        tb = [b for b in buttons(fr) if b["t"].strip().lower() == tab.lower()
                              and b["y"] >= 0 and b["y"] + b["h"] <= rect0["h"] + 5]
                        print(f"tab {tab} candidates:", tb, flush=True)
                        if not tb:
                            continue
                        c = tb[0]
                        real_click_xy(rect0["x"] + c["x"] + c["w"] / 2,
                                      rect0["y"] + c["y"] + c["h"] / 2)
                        result["clicked"].append("tab:" + tab)
                        page.wait_for_timeout(6000); shot(f"05-tab-{tab.lower()}")
                    rect = iframe_rect()
                    for scroll_i in range(8):
                        afq = app_frame()
                        if afq: fr, tq = afq
                        done_t = (any(c.startswith("tutorial-") for c in result["clicked"])
                                  or click_visible_claim(r"complete the tutorial", f"tutorial-{scroll_i}"))
                        done_l = (any(c.startswith("level5-") for c in result["clicked"])
                                  or click_visible_claim(r"reach level 5", f"level5-{scroll_i}"))
                        if done_t and done_l:
                            break
                        page.mouse.move(rect["x"] + rect["w"] / 2, rect["y"] + rect["h"] / 2)
                        page.mouse.wheel(0, 600)
                        page.wait_for_timeout(2500)
                        shot(f"05-scroll-{scroll_i}")
            nav("Home")
            page.wait_for_timeout(4000); shot("05-home-after")


        if mode == "work":
            # User order 18 Dec 13:28 "Kerjakan semuanya" + "Di vm".
            # Pocket -> Daily Login -> Tower 2.0 -> upgrade quest -> milestone.
            steps = result.setdefault("steps", [])
            def refresh():
                nonlocal fr, t
                afx = app_frame()
                if afx: fr, t = afx
                return t
            def bal():
                refresh(); return parse_balance(t)
            def vis_buttons():
                rect = iframe_rect()
                return rect, [b for b in buttons(fr)
                              if b["y"] >= 0 and b["y"] + b["h"] <= rect["h"] + 5
                              and b["x"] >= 0 and b["x"] + b["w"] <= rect["w"] + 5]
            def click_btn(b, label):
                rect = iframe_rect()
                real_click_xy(rect["x"] + b["x"] + b["w"] / 2, rect["y"] + b["y"] + b["h"] / 2)
                result["clicked"].append(label + ":" + b["t"].replace("\n", " ")[:60])
                page.wait_for_timeout(5000); refresh()
            def click_xy_logical(x, y, label):
                rect = iframe_rect()
                real_click_xy(rect["x"] + x, rect["y"] + y)
                result["clicked"].append(label)
                page.wait_for_timeout(1200); refresh()
            def find_btn(pat, exact=False):
                rect, vb = vis_buttons()
                hits = [b for b in vb if (b["t"].strip().lower() == pat.lower() if exact
                                          else re.search(pat, b["t"], re.I))]
                hits.sort(key=lambda b: b["w"] * b["h"])
                return hits
            def close_panels():
                for _ in range(3):
                    hits = find_btn(r"^(hide|ok|continue|close)$", exact=False)
                    hits = [b for b in hits if b["t"].strip().lower() in ("hide", "ok", "continue", "close")]
                    if not hits: break
                    hits.sort(key=lambda b: b["y"])  # topmost sheet first
                    click_btn(hits[0], "close")
            def dump(tag):
                refresh(); shot(tag)
                rect, vb = vis_buttons()
                print(f"[{tag}] balance={parse_balance(t)} rect={rect}", flush=True)
                print(f"[{tag}] visible:", json.dumps(vb, ensure_ascii=False)[:3500], flush=True)
                print(f"[{tag}] text:", t[:2500].replace("\n", " | "), flush=True)

            b0 = bal(); steps.append({"step": "start", "balance": b0})
            dump("10-work-home")

            # 1) Piggy Pocket +300: try coin circle left of Play, then
            #    left-column piggy icon; click Collect only if visible
            #    with +300 context. Never Break/Upgrade Piggy Bank/Buy.
            pocket_done = False
            for label, (cx, cy) in [("coin-left-of-play", (105, 554))]:
                if pocket_done: break
                click_xy_logical(cx, cy, "pocket-open:" + label)
                dump("11-pocket-" + label)
                hits = [b for b in find_btn(r"^collect$", exact=False)
                        if b["t"].strip().lower() == "collect"]
                ctx_ok = "+300" in t or "pocket" in t.lower()
                print(f"collect hits={hits} ctx_ok={ctx_ok}", flush=True)
                if hits and ctx_ok:
                    click_btn(hits[0], "pocket-collect")
                    dump("12-pocket-after-collect")
                    close_panels()
                    b1 = bal()
                    steps.append({"step": "pocket", "via": label, "before": b0, "after": b1})
                    pocket_done = (b1 is not None and b0 is not None and b1 > b0)
                    b0 = b1
                else:
                    close_panels()
            if not pocket_done:
                steps.append({"step": "pocket", "result": "not_claimed", "balance": bal()})

            # 2) Daily Login (strict logic already in try_daily_claim)
            refresh()
            dl = try_daily_claim(fr, t, "work-home")
            if not dl:
                q = find_btn("quests", exact=True)
                if q:
                    click_btn(q[0], "nav")
                    dump("13-quests")
                    dl = try_daily_claim(fr, t, "work-quests")
            steps.append({"step": "daily_login", "clicked": dl, "balance": bal()})
            close_panels()
            h = find_btn("home", exact=True)
            if h: click_btn(h[0], "nav")
            dump("14-work-home2")
            # 3) Tower 2.0: Play sheet -> Tower 2.0 card -> level select
            close_panels()
            play = [b for b in find_btn("play", exact=True)]
            print("play hits:", play, flush=True)
            if play:
                click_btn(play[0], "play")
                dump("15-play-sheet")
                tw = [b for b in find_btn(r"tower 2\.0") if "madness" not in b["t"].lower()]
                print("tower2 hits:", tw, flush=True)
                if tw:
                    click_btn(tw[0], "tower2")
                    page.wait_for_timeout(15000)
                    dump("16-tower2")
                    lv = [b for b in find_btn(r"^level 26\b") if b["h"] > 60]
                    print("level26 hits:", lv, flush=True)
                    if lv:
                        click_btn(lv[0], "level26")
                        page.wait_for_timeout(12000)
                        dump("17-level26")
                        st = find_btn(r"start the battle")
                        print("start hits:", st, flush=True)
                        if st:
                            click_btn(st[0], "start-battle")
                            page.wait_for_timeout(8000)
                        # Battle loop (also resumes an in-progress battle:
                        # Tower card says Continue, End round already visible)
                        def field_caps():
                            rect, vb = vis_buttons()
                            caps = []
                            for b in vb:
                                m = re.match(r"^(\d+)\n(\d+)-(\d+)$", b["t"].strip())
                                if m and 60 < b["w"] < 130:
                                    caps.append({"hp": int(m.group(1)), "atk": int(m.group(3)),
                                                 "x": b["x"] + b["w"] / 2, "y": b["y"] + b["h"] / 2,
                                                 "raw": b})
                            # dedupe near-identical positions
                            out = []
                            for c in sorted(caps, key=lambda c: (c["y"], c["x"])):
                                if not any(abs(c["x"] - o["x"]) < 30 and abs(c["y"] - o["y"]) < 30 for o in out):
                                    out.append(c)
                            return out
                        def battle_state():
                            refresh()
                            caps = field_caps()
                            return {"hand": [c for c in caps if c["y"] > 540],
                                    "own": [c for c in caps if 300 < c["y"] <= 540],
                                    "enemy": [c for c in caps if c["y"] <= 300],
                                    "end_round": bool(find_btn(r"^end round$")),
                                    "won": bool(find_btn(r"go to the next level")),
                                    "lost": bool(find_btn(r"^(try again|go home)$"))}
                        outcome = "unknown"
                        for rnd in range(40):
                            bs = battle_state()
                            print(f"round {rnd}: hand={len(bs['hand'])} own={[(c['hp'],c['atk']) for c in bs['own']]} "
                                  f"enemy={[(c['hp'],c['atk']) for c in bs['enemy']]} end={bs['end_round']} won={bs['won']} lost={bs['lost']}", flush=True)
                            shot(f"18-battle-r{rnd}")
                            if bs["won"]:
                                outcome = "won"; break
                            if bs["lost"]:
                                outcome = "lost"; break
                            if not bs["end_round"]:
                                outcome = "no_battle_ui"; break
                            # place hand caps into front row slots
                            slots = [(90, 390), (206, 390), (322, 390), (90, 485), (206, 485), (322, 485)]
                            placed = 0
                            print(f"round {rnd} placing", flush=True)
                            for hc in list(bs["hand"]):
                                bs2 = battle_state()
                                if not bs2["hand"]: break
                                hc = bs2["hand"][0]
                                click_xy_logical(hc["x"], hc["y"], f"r{rnd}-select-hand")
                                page.wait_for_timeout(1500)
                                slot = slots[min(len(bs2["own"]), 5)]
                                click_xy_logical(slot[0], slot[1], f"r{rnd}-place-{slot}")
                                page.wait_for_timeout(2500)
                                placed += 1
                            # attack: each own field cap once -> weakest enemy
                            print(f"round {rnd} attacking", flush=True)
                            acted_pos = set()
                            for _ in range(8):
                                bs3 = battle_state()
                                if bs3["won"] or bs3["lost"] or not bs3["enemy"]:
                                    break
                                todo = [c for c in bs3["own"]
                                        if (round(c["x"]), round(c["y"])) not in acted_pos]
                                if not todo:
                                    break
                                oc = sorted(todo, key=lambda c: -c["atk"])[0]
                                acted_pos.add((round(oc["x"]), round(oc["y"])))
                                before = [(round(c["x"]), c["hp"]) for c in bs3["enemy"]]
                                click_xy_logical(oc["x"], oc["y"], f"r{rnd}-select-own")
                                page.wait_for_timeout(1000)
                                tgt = min(bs3["enemy"], key=lambda c: c["hp"])
                                click_xy_logical(tgt["x"], tgt["y"], f"r{rnd}-attack")
                                page.wait_for_timeout(2500)
                                bs4 = battle_state()
                                after = [(round(c["x"]), c["hp"]) for c in bs4["enemy"]]
                                print(f"  attack own@{oc['x']:.0f},{oc['y']:.0f} atk{oc['atk']} -> {before} => {after}", flush=True)
                            bs5 = battle_state()
                            if bs5["won"]:
                                outcome = "won"; break
                            if bs5["lost"]:
                                outcome = "lost"; break
                            print(f"round {rnd} ending", flush=True)
                            er = find_btn(r"^end round$")
                            if not er:
                                outcome = "no_end_round"; break
                            click_btn(er[0], f"r{rnd}-end-round")
                            page.wait_for_timeout(10000)
                        dump("19-battle-end")
                        gh = find_btn(r"^go home$")
                        if gh:
                            click_btn(gh[0], "go-home"); page.wait_for_timeout(6000)
                        steps.append({"step": "tower26_battle", "outcome": outcome, "balance": bal()})
                        print("TOWER26 OUTCOME:", outcome, flush=True)
            steps.append({"step": "tower_open", "balance": bal()})
            # 4) Upgrade quest: open caps tab (nav shows cap count)
            close_panels()
            caps_nav = [b for b in find_btn(r"^\d+$") if b["y"] > 560]
            print("caps nav:", caps_nav, flush=True)
            if caps_nav:
                click_btn(caps_nav[0], "nav-caps")
                page.wait_for_timeout(8000)
                dump("20-caps")
                # census caps list for Common duplicates (same design)
                seen = {}
                for i in range(0):
                    refresh()
                    for m in re.finditer(r"#(\d+)\s*\n#(\d+)\s*\n([^\n]+)\n(Common\+?|Rare\+?)", t):
                        seen[m.group(1)] = (m.group(3).strip(), m.group(2), m.group(4))
                    lm = find_btn(r"load more")
                    if lm:
                        click_btn(lm[0], "load-more"); page.wait_for_timeout(4000)
                    rect = iframe_rect()
                    page.mouse.move(rect["x"] + rect["w"] / 2, rect["y"] + 350)
                    page.mouse.wheel(0, 900); page.wait_for_timeout(2500)
                from collections import Counter
                commons = [(n, num) for n, num, g in seen.values() if g == "Common"]
                dup = [k for k, v in Counter(commons).items() if v >= 2]
                print(f"CENSUS total={len(seen)} commons={len(commons)} dup_designs={dup}", flush=True)
                result["census"] = {"total": len(seen), "dup": [list(d) for d in dup]}
                dump("21-census-end")
                # open duplicate Common cap detail via card container JS
                def find_card(name):
                    return fr.evaluate("""(name) => {
                      const els = [...document.querySelectorAll('div')];
                      const hits = els.filter(e => {
                        const tx = e.innerText || '';
                        if (!tx.includes(name) || !/\bCommon\b/.test(tx) || /Common\+/.test(tx)) return false;
                        const r = e.getBoundingClientRect();
                        return r.width > 130 && r.width < 220 && r.height > 160 && r.height < 300
                               && r.y >= 0 && r.y + r.height <= 695;
                      }).sort((a,b)=>a.getBoundingClientRect().height-b.getBoundingClientRect().height);
                      if (!hits.length) return null;
                      const r = hits[0].getBoundingClientRect();
                      return {x:r.x+r.width/2, y:r.y+r.height/2, t:(hits[0].innerText||'').slice(0,80)};
                    }""", name)
                # collection route: Common tab -> Puppet Street collection
                cm = [b for b in find_btn("common", exact=True) if b["y"] < 120]
                print("common tab:", cm, flush=True)
                if cm:
                    click_btn(cm[0], "tab-common"); page.wait_for_timeout(5000)
                    dump("22-collections")
                    row = fr.evaluate("""() => {
                      const els=[...document.querySelectorAll('div')];
                      const hits=els.filter(e=>{const tx=e.innerText||'';
                        if(!tx.includes('Puppet Street')) return false;
                        const r=e.getBoundingClientRect();
                        return r.width>300&&r.height>40&&r.height<110&&r.y>=0&&r.y+r.height<=695;})
                        .sort((a,b)=>a.getBoundingClientRect().height-b.getBoundingClientRect().height);
                      if(!hits.length) return null;
                      const r=hits[0].getBoundingClientRect();
                      return {x:r.x+r.width/2,y:r.y+r.height/2,t:(hits[0].innerText||'').slice(0,80)};}""")
                    print("puppet collection row:", row, flush=True)
                    if row:
                        click_xy_logical(row["x"], row["y"], "collection-puppet")
                        page.wait_for_timeout(7000)
                        dump("23-collection-detail")
                    # Kapuzya collection: Common #2 duplicate known
                    rect = iframe_rect()
                    page.mouse.move(rect["x"] + rect["w"] / 2, rect["y"] + 350)
                    page.mouse.wheel(0, 700); page.wait_for_timeout(2500)
                    krow = fr.evaluate("""() => {
                      const els=[...document.querySelectorAll('div')];
                      const hits=els.filter(e=>{const tx=e.innerText||'';
                        if(!tx.includes('Kapuzya')) return false;
                        const r=e.getBoundingClientRect();
                        return r.width>300&&r.height>40&&r.height<110&&r.y>=0&&r.y+r.height<=695;})
                        .sort((a,b)=>a.getBoundingClientRect().height-b.getBoundingClientRect().height);
                      if(!hits.length) return null;
                      const r=hits[0].getBoundingClientRect();
                      return {x:r.x+r.width/2,y:r.y+r.height/2,t:(hits[0].innerText||'').slice(0,80)};}""")
                    print("kapuzya row:", krow, flush=True)
                    if krow:
                        click_xy_logical(krow["x"], krow["y"], "collection-kapuzya")
                        page.wait_for_timeout(7000)
                        dump("24-kapuzya")
                    # check other top collections for Common x>=2
                    for cname in ["Honey Pot", "Rocker Mice", "Smokin"]:
                        rect = iframe_rect()
                        page.mouse.move(rect["x"] + rect["w"] / 2, rect["y"] + 350)
                        page.mouse.wheel(0, -2000); page.wait_for_timeout(2000)
                        crow = fr.evaluate("""(nm) => {
                          const els=[...document.querySelectorAll('div')];
                          const hits=els.filter(e=>{const tx=e.innerText||'';
                            if(!tx.includes(nm)) return false;
                            const r=e.getBoundingClientRect();
                            return r.width>300&&r.height>40&&r.height<110&&r.y>=0&&r.y+r.height<=695;})
                            .sort((a,b)=>a.getBoundingClientRect().height-b.getBoundingClientRect().height);
                          if(!hits.length) return null;
                          const r=hits[0].getBoundingClientRect();
                          return {x:r.x+r.width/2,y:r.y+r.height/2};}""", cname)
                        print(cname, "row:", crow, flush=True)
                        if crow:
                            click_xy_logical(crow["x"], crow["y"], "collection-"+cname)
                            page.wait_for_timeout(6000)
                            dump("25-"+cname.replace(" ","-").lower())
            result["work_balance"] = bal()

        af3 = app_frame()
        if af3:
            fr, t3 = af3
            result["app_text_after"] = t3[:8000]
            m = re.search(r"SIGMA393.{0,80}?(\d{1,3}(?:[ ,]\d{3})+)", t3, re.S)
            result["balance_after"] = (int(m.group(1).replace(" ", "").replace(",", ""))
                                       if m else result.get("balance_before"))
            print("APP TEXT AFTER:\n", t3[:4000], flush=True)
            print("balance_after:", result["balance_after"], flush=True)
        if mode == "diagnose":
            result["state"] = "DIAGNOSED"
        elif mode == "claims":
            result["state"] = "CLAIMS_TRIED"
        elif mode == "work":
            result["state"] = "WORK_DONE"
        else:
            result["state"] = "CLAIM_CLICKED" if claimed else "NO_CLAIMABLE_OBSERVED"
        shot("06-final")
        with open(os.path.join(OUT, f"{TAG}-{stamp}.json"), "w") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        ctx.close()
        print("RESULT_STATE", result["state"], "clicked", result["clicked"],
              "balance", result.get("balance_before"), "->", result.get("balance_after"))
        return 0


if __name__ == "__main__":
    for attempt in range(2):
        try:
            sys.exit(main())
        except Exception as e:
            if "TargetClosedError" in type(e).__name__ or "crashed" in str(e).lower():
                print(f"PAGE_CRASHED attempt {attempt}: {e}", flush=True)
                if attempt == 0:
                    time.sleep(10); continue
                print("RESULT_STATE PAGE_CRASHED"); sys.exit(6)
            raise
