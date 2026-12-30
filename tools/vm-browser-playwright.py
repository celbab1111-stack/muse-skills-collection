"""VM browser via local CONNECT relay + Playwright.
Usage: start proxy first: python3 ~/workspace/tools/vm_browser_proxy.py &
Then run Playwright with proxy=http://127.0.0.1:8888 and ignore_https_errors=True.
Why: Chromium/Playwright in this VM fail ERR_TUNNEL_CONNECTION_FAILED against the
egress proxy directly (proxy auth + TLS inspection). The relay does the authenticated
CONNECT to hatch-egress-proxy:3128, Chromium talks to localhost unauthenticated,
and ignore_https_errors handles the egress CA.
Verified 3 Dec 2026 19:00 WIB: example.com 200, pr.social/login 200.
Limitation: Turnstile still stalls at "Checking your Browser..." on datacenter IP.
"""
from playwright.sync_api import sync_playwright
import sys
url = sys.argv[1] if len(sys.argv) > 1 else "https://pr.social/login"
with sync_playwright() as p:
    b = p.chromium.launch(proxy={"server": "http://127.0.0.1:8888"}, args=["--no-sandbox"])
    ctx = b.new_context(ignore_https_errors=True)
    pg = ctx.new_page()
    r = pg.goto(url, timeout=30000)
    print(r.status, pg.title(), pg.url)
    b.close()
