#!/usr/bin/env python3
"""TikTak one manual session via Telegram Web persistent profile.
Usage: tiktak_tool.py [click-label ...]  (labels clicked in order inside app)
Blocks wallet/pay/buy/trade/sell/withdraw/stars/ton labels."""
import os, subprocess, sys, time
from datetime import datetime

PROFILE = os.path.expanduser("~/workspace/telegram-persistent-profile")
OUT = os.path.join(PROFILE, "runs"); os.makedirs(OUT, exist_ok=True)
RELAY = "http://127.0.0.1:8888"
BAD = ["wallet", "connect", "pay", "buy", "deposit", "trade", "sell",
       "withdraw", "stars", "ton ", "top up", "exchange", "auction", "send"]

def profile_busy():
    r = subprocess.run(["pgrep", "-af",
                        "user-data-dir=/home/hatch/workspace/telegram-persistent-profil[e]"],
                       capture_output=True, text=True)
    for line in r.stdout.splitlines():
        cmd = line.split(" ", 1)[1] if " " in line else ""
        if "chrom" in cmd and "bash" not in cmd.split(" ")[0]:
            return True
    # other queued bot tasks (heo_queue pattern list), excluding ourselves
    r = subprocess.run(["pgrep", "-af",
                        "bluzo_|nuvio_|fish_empire|myage_|epic_|orbit_|oldman_|pippin_|feed_|claim_feed|heo_task|capsgame_telegram|telegram_proof|looty_telegram|mrkt_|telegram_guard"],
                       capture_output=True, text=True)
    me = str(os.getpid())
    for line in r.stdout.splitlines():
        pid = line.split(" ", 1)[0]
        if pid != me and "pgrep" not in line:
            return True
    return False

def wait_free(seconds):
    deadline = time.time() + seconds
    while time.time() < deadline:
        if not profile_busy():
            print("profile free", flush=True); return True
        print("profile busy, wait", flush=True); time.sleep(15)
    return not profile_busy()

def main():
    labels = sys.argv[1:]
    if not wait_free(2700):
        print("RESULT_STATE PROFILE_BUSY_TIMEOUT"); return 4
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            PROFILE, headless=False, proxy={"server": RELAY},
            ignore_https_errors=True, viewport={"width": 412, "height": 915},
            device_scale_factor=2.625, is_mobile=True, has_touch=True,
            user_agent=("Mozilla/5.0 (Linux; Android 14; Pixel 8) "
              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"),
            args=["--no-sandbox", "--disable-dev-shm-usage",
                  "--use-gl=angle", "--use-angle=swiftshader",
                  "--enable-unsafe-webgpu", "--enable-webgl",
                  "--ignore-gpu-blocklist", "--enable-gpu-rasterization"])
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        # TikTak gates desktop ("play on your smartphone"): present mobile
        # UA + android platform only to tik-tak.fun, Telegram stays desktop.
        def _mobile_route(route):
            url = route.request.url
            import re as _re
            m = _re.search(r"tgWebAppPlatform=([^&#]+)", url)
            if m: print("PLATFORM_PARAM", m.group(1), flush=True)
            url = _re.sub(r"tgWebAppPlatform=[^&#]+", "tgWebAppPlatform=android", url)
            headers = dict(route.request.headers)
            headers["user-agent"] = ("Mozilla/5.0 (Linux; Android 14; SM-S918B) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
            route.continue_(url=url, headers=headers)
        ctx.route("**tik-tak.fun/**", _mobile_route)
        ctx.add_init_script("""() => {
          
          const ua = 'Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36';
          Object.defineProperty(navigator, 'userAgent', {get: () => ua});
          Object.defineProperty(navigator, 'platform', {get: () => 'Linux armv8l'});
          Object.defineProperty(navigator, 'maxTouchPoints', {get: () => 5});
          window.ontouchstart = window.ontouchstart || (() => {});
        }""")
        page.on("requestfailed", lambda r: print("REQFAIL", r.url[:160], r.failure, flush=True))
        page.on("console", lambda m: print("CONSOLE", m.type, m.text[:200], flush=True) if m.type in ("error", "warning") else None)
        page.on("response", lambda r: print("RESP", r.status, r.url[:160], flush=True) if r.status >= 400 else None)
        page.on("request", lambda r: print("REQ", r.method, r.url[:160], flush=True) if "tik-tak" in r.url and not any(x in r.url for x in (".png", ".jpg", ".webp", ".svg", ".woff", ".css", ".js")) else None)
        page.on("websocket", lambda ws: print("WS", ws.url[:160], flush=True))

        def shot(name):
            try: page.screenshot(path=os.path.join(OUT, f"tiktak-{stamp}-{name}.png"))
            except Exception as e: print("shot", e)

        def body():
            try: return page.evaluate("() => document.body?document.body.innerText:''")
            except Exception: return ""

        def real_click(x, y):
            page.mouse.move(x, y); page.wait_for_timeout(300)
            page.mouse.down(); page.wait_for_timeout(120); page.mouse.up()

        def confirm_dialog():
            page.wait_for_timeout(3000)
            cf = page.evaluate("""() => {
              const b = [...document.querySelectorAll('button')]
                .find(b => /^(confirm|open|launch|ok)$/i.test((b.innerText||'').trim()));
              if (!b) return null; const r = b.getBoundingClientRect();
              return {x:r.x+r.width/2, y:r.y+r.height/2, t:b.innerText.trim()};
            }""")
            # only click Confirm (external link dialog), not generic Open
            if cf and cf["t"].lower() == "confirm":
                real_click(cf["x"], cf["y"]); print("clicked CONFIRM", flush=True)

        page.goto("https://web.telegram.org/a/", timeout=60000, wait_until="domcontentloaded")
        for hw in range(12):
            page.wait_for_timeout(10000)
            bt = body().lower()
            print(f"homewait {hw} len={len(bt)} qr={'qr code' in bt} chats={'archived chats' in bt or 'search' in bt}", flush=True)
            if "archived chats" in bt:
                break
            if "log in to telegram" in bt and "qr code" in bt and hw >= 5:
                shot("01-qr")
                print("RESULT_STATE QR_LOGIN_NEEDED"); ctx.close(); return 2
        shot("01-home")

        launched = False
        for attempt in range(3):
            try:
                s = page.get_by_placeholder("Search").first
                s.click(timeout=5000); s.fill(""); page.wait_for_timeout(1000)
                s.fill("TikTakClocksbot")
            except Exception as e:
                print("search locator fail, mouse fallback", e, flush=True)
                real_click(300, 50); page.wait_for_timeout(1000)
                page.keyboard.press("Control+a"); page.keyboard.press("Backspace")
                page.keyboard.type("TikTakClocksbot", delay=80)
            for _ in range(8):
                page.wait_for_timeout(4000)
                if "tiktak" in body().lower(): break
            if "tiktak" in body().lower():
                break
            print(f"search attempt {attempt} no TikTak, reload", flush=True)
            page.reload(timeout=60000, wait_until="domcontentloaded")
            page.wait_for_timeout(10000)
        shot("02-search")
        print("SEARCH TEXT:\n", body()[:2000], flush=True)

        box = page.evaluate("""() => {
          const els = [...document.querySelectorAll('div,a,li')];
          const hit = els.filter(e => /tiktak/i.test(e.innerText||'') &&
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
        print("open box:", box, flush=True)
        if box:
            real_click(box["x"], box["y"]); launched = True
            confirm_dialog()
        if not launched:
            row = page.evaluate("""() => {
              const els = [...document.querySelectorAll('div,a,li')];
              const hit = els.filter(e => /tiktak/i.test((e.innerText||'').trim()) &&
                                          (e.innerText||'').length < 200)
                             .sort((a,b)=>(a.innerText||'').length-(b.innerText||'').length)[0];
              if (!hit) return null; const r = hit.getBoundingClientRect();
              return {x:r.x+Math.min(r.width/2,120), y:r.y+r.height/2};
            }""")
            print("bot row:", row, flush=True)
            if row:
                real_click(row["x"], row["y"]); page.wait_for_timeout(8000)
                shot("03-botchat"); print("BOTCHAT:\n", body()[-2500:], flush=True)
                for pat in ["start", "open app", "launch app", "play", "open", "tiktak"]:
                    b = page.evaluate("""(pat) => {
                      const btn = [...document.querySelectorAll('button')]
                        .find(b => (b.innerText||'').trim().toLowerCase() === pat);
                      if (!btn) return null; const r = btn.getBoundingClientRect();
                      return {x:r.x+r.width/2, y:r.y+r.height/2};
                    }""", pat)
                    if b:
                        real_click(b["x"], b["y"]); launched = True
                        print("launch click", pat, flush=True)
                        page.wait_for_timeout(5000)
                        if pat == "start":
                            continue
                        break
                confirm_dialog()

        def app_frame():
            best = None
            for fr in page.frames:
                if fr == page.main_frame: continue
                try: t = fr.evaluate("() => document.body?document.body.innerText:''")
                except Exception: t = ""
                if "telegram.org" in fr.url: continue
                if best is None or len(t) > len(best[1]): best = (fr, t)
            return best

        af = None
        for w in range(20):
            page.wait_for_timeout(5000)
            af = app_frame()
            print(f"wait {w} frame={af[0].url.split('#')[0][:90] if af else None} len={len(af[1]) if af else 0}", flush=True)
            if af and len(af[1]) > 30:
                break
        shot("04-app")
        if not af:
            print("RESULT_STATE NO_APP_FRAME"); print("MAIN:\n", body()[-2000:])
            ctx.close(); return 3

        def dump(tag):
            fr, t = app_frame() or (None, "")
            print(f"--- {tag} APP TEXT ---\n{t[:4000]}", flush=True)
            if fr:
                try:
                    btns = fr.evaluate("""() => [...document.querySelectorAll('button,[role=button],a')]
                      .map(b=>{const r=b.getBoundingClientRect();
                        return {t:(b.innerText||'').trim().slice(0,80),x:r.x,y:r.y,w:r.width,h:r.height}})
                      .filter(x=>x.t && x.w>10 && x.h>10)""")
                    print(f"--- {tag} BUTTONS ---")
                    for b in btns: print("BTN", b)
                except Exception as e: print("btn dump fail", e)
            shot(tag)
            return fr, t

        # loading watchdog: server slow; wait, reload once midway
        for r in range(10):
            page.wait_for_timeout(20000)
            fr, t = app_frame() or (None, "")
            has_reload = False
            if fr:
                try:
                    has_reload = fr.evaluate("""() => [...document.querySelectorAll('button')]
                      .some(b => /^(reload|muat ulang)$/i.test((b.innerText||'').trim()))""")
                except Exception:
                    pass
            print(f"loadwait {r} len={len(t)} reload_btn={has_reload}", flush=True)
            shot(f"04b-load-{r}")
            if not has_reload:
                break
            if r == 99:
                hit = fr.evaluate("""() => {
                  const b = [...document.querySelectorAll('button')]
                    .find(b => /muat ulang|reload/i.test(b.innerText||''));
                  if (!b) return null; const r = b.getBoundingClientRect();
                  return {x:r.x+r.width/2, y:r.y+r.height/2};
                }""")
                if hit:
                    try:
                        bb = fr.frame_element().bounding_box()
                        ox, oy = (bb["x"], bb["y"]) if bb else (0, 0)
                    except Exception:
                        ox, oy = 0, 0
                    print("click reload", hit, flush=True)
                    real_click(ox + hit["x"], oy + hit["y"])
                    page.wait_for_timeout(30000)
        dump("05-initial")
        for i, label in enumerate(labels):
            low = label.lower()
            if any(b in low for b in BAD):
                print(f"BLOCKED label {label}"); continue
            fr, t = app_frame() or (None, "")
            if not fr: break
            hit = fr.evaluate("""(label) => {
              const els = [...document.querySelectorAll('button,[role=button],a,div,span,img')];
              const hits = els.filter(e => ((e.innerText||e.alt||'').trim().toLowerCase()).includes(label))
                .map(e=>{const r=e.getBoundingClientRect();
                  return {t:(e.innerText||e.alt||'').trim().slice(0,80),x:r.x,y:r.y,w:r.width,h:r.height}})
                .filter(x=>x.w>8 && x.h>8 && x.w<700 && x.h<400)
                .sort((a,b)=>(a.w*a.h)-(b.w*b.h));
              return hits[0] || null;
            }""", low)
            print(f"click[{i}] {label!r} -> {hit}", flush=True)
            if not hit:
                print("NOT FOUND", label); continue
            if any(b in hit["t"].lower() for b in BAD):
                print("BLOCKED hit", hit); continue
            try:
                fe = fr.frame_element(); bb = fe.bounding_box()
                ox, oy = (bb["x"], bb["y"]) if bb else (0, 0)
            except Exception:
                ox, oy = 0, 0
            real_click(ox + hit["x"] + hit["w"]/2, oy + hit["y"] + hit["h"]/2)
            page.wait_for_timeout(6000)
            dump(f"06-after-{i}")
        print("RESULT_STATE DONE")
        ctx.close(); return 0

if __name__ == "__main__":
    sys.exit(main())
