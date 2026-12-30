#!/usr/bin/env python3
"""SunCrown lewat proxy residensial QuanticData, hemat kuota trial 100MB.

Relay HTTP lokal (127.0.0.1:8899) -> gateway QuanticData (auth dari file
kredensial mode 600, tidak pernah dicetak) -> internet. Relay menghitung
byte dua arah, hanya mengizinkan domain game+Cloudflare (+ipify utk cek),
dan memutus koneksi baru bila anggaran sesi/kuota terlampaui.

Mode:
  selftest            uji parser/allowlist/anggaran tanpa jaringan
  check [--mb 2]      cek IP keluar lewat proxy (hemat, 1 request kecil)
  login               buka halaman login SunCrown di profil persisten VM
                      lewat relay; kredensial akun dari env SUNCROWN_EMAIL/
                      SUNCROWN_PASSWORD sesaat (tidak disimpan). Tanpa env
                      itu hanya membuka halaman dan melaporkan status.
  serve [--mb N]      jalankan relay saja (untuk suncrown_bot EGRESS_PROXY=
                      http://127.0.0.1:8899)

Kuota: total trial 100MB, pemakaian kumulatif dicatat di quota.json;
berhenti (fail-closed) sebelum sisa < 5MB. Kedaluwarsa trial 20 Des 02:07 WIB.
"""
import argparse, base64, json, os, socket, sys, threading, time
from pathlib import Path
from urllib.parse import urlparse

HOME = Path.home()
CRED_FILE = HOME / "workspace/tools/vm-escape/.quanticdata-proxy.env"
QUOTA_FILE = Path(__file__).with_name("quota.json")
PROFILE = HOME / "workspace/suncrown-persistent-profile"
RELAY_PORT = 8899
TOTAL_MB = 100.0
RESERVE_MB = 5.0
# Allowlist KETAT login saja (perintah user 17 Des 13:54): domain lain ditolak.
ALLOW_SUFFIX = ("suncrown.tapegame.org", "challenges.cloudflare.com")
CHECK_SUFFIX = ("api.ipify.org",)  # hanya mode check
state_allow = {"check": False}
BLOCK_TYPES = {"image", "media", "font"}  # hemat kuota di Playwright

state = {"bytes": 0, "budget": 0, "lock": threading.Lock()}


def load_proxy():
    """Baca URL proxy dari env QD_PROXY_URL atau file kredensial (mode 600)."""
    url = os.environ.get("QD_PROXY_URL")
    lines = HOME / "workspace/tools/vm-escape/.quanticdata-lines.json"
    if not url and lines.exists():
        try:  # format resmi: user:pass@host:port
            s = json.loads(lines.read_text())["payload"]["proxies"][0]
            url = "http://" + s
        except Exception:
            pass
    if not url and CRED_FILE.exists():
        for line in CRED_FILE.read_text().splitlines():
            if line.startswith("EGRESS_PROXY="):
                url = line.split("=", 1)[1].strip().strip("\"'")
    if not url:
        return None
    u = urlparse(url)
    if not u.hostname:
        return None
    return {"host": u.hostname, "port": u.port or 10000,
            "user": u.username or "", "pass": u.password or ""}


def allowed(host):
    h = (host or "").lower().split(":")[0]
    suffixes = ALLOW_SUFFIX + (CHECK_SUFFIX if state_allow["check"] else ())
    return any(h == s or h.endswith("." + s) for s in suffixes)


def quota_used_mb():
    try:
        return float(json.loads(QUOTA_FILE.read_text())["used_mb"])
    except Exception:
        return 0.0


def quota_add(mb):
    used = quota_used_mb() + mb
    QUOTA_FILE.write_text(json.dumps(
        {"used_mb": round(used, 4), "total_mb": TOTAL_MB,
         "updated": time.strftime("%Y-%m-%dT%H:%M:%S%z")}))
    return used


def budget_ok():
    with state["lock"]:
        return state["bytes"] < state["budget"]


def pump(a, b):
    try:
        while True:
            data = a.recv(65536)
            if not data:
                break
            with state["lock"]:
                state["bytes"] += len(data)
            if not budget_ok():
                break
            b.sendall(data)
    except OSError:
        pass
    finally:
        for s in (a, b):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def handle(client, proxy):
    try:
        req = b""
        while b"\r\n\r\n" not in req and len(req) < 16384:
            chunk = client.recv(4096)
            if not chunk:
                return
            req += chunk
        first = req.split(b"\r\n", 1)[0].decode("latin1")
        parts = first.split()
        if len(parts) < 2:
            return
        method, target = parts[0].upper(), parts[1]
        hostport = target if method == "CONNECT" else urlparse(target).netloc
        if not allowed(hostport):
            client.sendall(b"HTTP/1.1 403 Blocked by quota allowlist\r\n\r\n")
            return
        if not budget_ok():
            client.sendall(b"HTTP/1.1 507 Quota budget reached\r\n\r\n")
            return
        upstream = socket.create_connection((proxy["host"], proxy["port"]),
                                            timeout=20)
        auth = base64.b64encode(
            f"{proxy['user']}:{proxy['pass']}".encode()).decode()
        if method == "CONNECT":
            upstream.sendall(
                f"CONNECT {hostport} HTTP/1.1\r\nHost: {hostport}\r\n"
                f"Proxy-Authorization: Basic {auth}\r\n\r\n".encode())
            resp = b""
            while b"\r\n\r\n" not in resp:
                chunk = upstream.recv(4096)
                if not chunk:
                    return
                resp += chunk
            if b" 200" not in resp.split(b"\r\n", 1)[0]:
                client.sendall(b"HTTP/1.1 502 Proxy auth/connect failed\r\n\r\n")
                return
            client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            rest = resp.split(b"\r\n\r\n", 1)[1]
            if rest:
                client.sendall(rest)
        else:  # HTTP biasa: teruskan dengan auth
            head, _, body = req.partition(b"\r\n\r\n")
            upstream.sendall(head + f"\r\nProxy-Authorization: Basic {auth}"
                             .encode() + b"\r\n\r\n" + body)
        t = threading.Thread(target=pump, args=(client, upstream), daemon=True)
        t.start()
        pump(upstream, client)
        t.join(timeout=2)
    except OSError:
        pass
    finally:
        try:
            client.close()
        except OSError:
            pass


def serve(proxy, budget_mb):
    state["budget"] = int(budget_mb * 1024 * 1024)
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", RELAY_PORT))
    srv.listen(64)
    return srv


def start_relay(proxy, budget_mb):
    """Nyalakan relay; kembalikan (srv, thread). Relay HANYA untuk login."""
    srv = serve(proxy, budget_mb)
    srv.settimeout(0.5)
    stop = threading.Event()
    def loop():
        while not stop.is_set():
            try:
                c, _ = srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=handle, args=(c, proxy), daemon=True).start()
    t = threading.Thread(target=loop, daemon=True); t.start()
    return srv, stop, t

def stop_relay(srv, stop, t):
    """Matikan relay dan VERIFIKASI port tertutup (proxy nonaktif)."""
    stop.set()
    try: srv.close()
    except OSError: pass
    t.join(timeout=3)
    for _ in range(20):
        probe = socket.socket()
        probe.settimeout(0.3)
        try:
            probe.connect(("127.0.0.1", RELAY_PORT)); probe.close()
            time.sleep(0.2)
        except OSError:
            return True  # koneksi ditolak = port tertutup
    return False

def run_relay(proxy, budget_mb, seconds=180):
    seconds = min(max(seconds, 10), 300)  # serve dibatasi waktu login
    srv, stop, t = start_relay(proxy, budget_mb)
    print(json.dumps({"relay": f"127.0.0.1:{RELAY_PORT}",
                      "budget_mb": budget_mb, "auto_stop_s": seconds,
                      "quota_used_mb": quota_used_mb()}), flush=True)
    try:
        t.join(timeout=seconds)
    except KeyboardInterrupt:
        pass
    finally:
        closed = stop_relay(srv, stop, t)
        mb = state["bytes"] / 1024 / 1024
        print(json.dumps({"session_mb": round(mb, 4), "relay_closed": closed,
                          "quota_used_mb": round(quota_add(mb), 4)}))


def guard_budget(want_mb):
    sisa = TOTAL_MB - quota_used_mb()
    if sisa <= RESERVE_MB:
        print(json.dumps({"error": "kuota hampir habis", "sisa_mb": sisa}))
        sys.exit(2)
    return min(want_mb, sisa - RESERVE_MB)


def cmd_check(proxy, mb):
    budget = guard_budget(mb)
    state_allow["check"] = True
    srv, stop, t = start_relay(proxy, budget)
    import urllib.request
    opener = urllib.request.build_opener(urllib.request.ProxyHandler(
        {"https": f"http://127.0.0.1:{RELAY_PORT}"}))
    try:
        ip = opener.open("https://api.ipify.org", timeout=30).read().decode()
        ok = True
    except Exception as e:  # noqa: BLE001
        ip, ok = f"gagal: {type(e).__name__}", False
    closed = stop_relay(srv, stop, t); state_allow["check"] = False
    used = state["bytes"] / 1024 / 1024
    print(json.dumps({"ok": ok, "exit_ip": ip, "relay_closed": closed,
                      "session_mb": round(used, 4),
                      "quota_used_mb": round(quota_add(used), 4),
                      "sisa_mb": round(TOTAL_MB - quota_used_mb(), 2)}))
    return 0 if ok else 1


def cmd_login(proxy, mb, seconds=180):
    budget = guard_budget(mb)
    deadline = time.time() + min(max(seconds, 30), 300)
    srv, stop, t = start_relay(proxy, budget)  # relay HANYA selama login
    sys.path.insert(0, "/home/hatch/.local/lib/python3.12/site-packages")
    from playwright.sync_api import sync_playwright
    cands = sorted((HOME / ".cache/ms-playwright").glob(
        "chromium-*/chrome-linux64/chrome"))
    PROFILE.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            str(PROFILE), headless=True,
            executable_path=str(cands[-1]) if cands else None,
            proxy={"server": f"http://127.0.0.1:{RELAY_PORT}"},
            viewport={"width": 1280, "height": 800},
            args=["--no-sandbox", "--disable-dev-shm-usage",
                  "--use-gl=swiftshader", "--enable-unsafe-swiftshader",
                  "--disk-cache-size=52428800"])
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.route("**/*", lambda r: r.abort()
                   if r.request.resource_type in BLOCK_TYPES else r.continue_())
        page.goto("https://suncrown.tapegame.org/?inv=zfy9s4bf&lang=en",
                  timeout=90000)
        page.wait_for_timeout(8000)
        text = page.inner_text("body")[:2000]
        email = os.environ.get("SUNCROWN_EMAIL")
        pw = os.environ.get("SUNCROWN_PASSWORD")
        status = {"title": page.title(),
                  "login_form": "password" in text.lower(),
                  "turnstile": "verify you are human" in text.lower(),
                  "creds_env": bool(email and pw)}
        # Login hanya bila kredensial sesaat diberikan lewat env oleh user.
        if email and pw and status["login_form"] and not status["turnstile"]:
            page.fill("input[type=email], input[name*=mail i]", email)
            page.fill("input[type=password]", pw)
            page.click("button:has-text('Log in'), button:has-text('Login'), "
                       "button[type=submit]")
            page.wait_for_timeout(10000)
            text2 = page.inner_text("body")[:2000]
            status["after_login_form"] = "password" in text2.lower()
            status["logged_in"] = not status["after_login_form"]
        # Login selesai/timeout: matikan proxy SEBELUM tutup browser;
        # trafik berikutnya langsung tanpa proxy.
        status["relay_closed"] = stop_relay(srv, stop, t)
        status["proxy_off_after_login"] = status["relay_closed"]
        ctx.close()
    used = state["bytes"] / 1024 / 1024
    status.update({"session_mb": round(used, 4),
                   "quota_used_mb": round(quota_add(used), 4),
                   "sisa_mb": round(TOTAL_MB - quota_used_mb(), 2)})
    print(json.dumps(status))
    return 0


def cmd_selftest():
    assert allowed("suncrown.tapegame.org")
    assert allowed("challenges.cloudflare.com")
    assert not allowed("example.com")
    assert not allowed("evil-tapegame.org.attacker.com")
    assert not allowed("tapegame.org") and not allowed("api.ipify.org")
    assert not allowed("cloudflare.com")
    p = load_proxy()
    print(json.dumps({"selftest": "OK", "proxy_configured": bool(p),
                      "gateway": p["host"] if p else None,
                      "quota_used_mb": quota_used_mb(),
                      "sisa_mb": round(TOTAL_MB - quota_used_mb(), 2)}))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["selftest", "check", "login", "serve"])
    ap.add_argument("--mb", type=float, default=2.0)
    ap.add_argument("--seconds", type=int, default=180,
                    help="batas waktu relay login (maks 300)")
    a = ap.parse_args()
    if a.mode == "selftest":
        sys.exit(cmd_selftest())
    proxy = load_proxy()
    if not proxy:
        print(json.dumps({"error": "kredensial proxy tidak ditemukan",
                          "cari": "env QD_PROXY_URL atau EGRESS_PROXY di "
                                  + str(CRED_FILE)}))
        sys.exit(2)
    if a.mode == "check":
        sys.exit(cmd_check(proxy, a.mb))
    elif a.mode == "login":
        sys.exit(cmd_login(proxy, max(a.mb, 10.0), a.seconds))
    else:
        run_relay(proxy, guard_budget(a.mb), a.seconds)
