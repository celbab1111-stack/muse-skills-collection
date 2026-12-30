import os
from playwright.sync_api import sync_playwright
PROFILE=os.path.expanduser("~/workspace/longyu-profile")
OUT=os.path.expanduser("~/workspace/tools/longyu/runs")
with sync_playwright() as p:
    ctx=p.chromium.launch_persistent_context(PROFILE,headless=True,
        executable_path=os.path.expanduser("~/.cache/ms-playwright/chromium-1259/chrome-linux64/chrome"),
        proxy={"server":"http://127.0.0.1:8888"},ignore_https_errors=True,
        viewport={"width":1280,"height":900},
        user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        args=["--no-sandbox","--disable-dev-shm-usage"])
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on("response",lambda r: print("RESP",r.status,r.url[:120],flush=True) if "api.longyu" in r.url or "x.com" in r.url else None)
    page.goto("https://mine.longyu.network/mine",timeout=60000,wait_until="domcontentloaded")
    page.wait_for_timeout(6000)
    page.get_by_text("Continue with X").first.click(timeout=10000)
    for i in range(12):
        page.wait_for_timeout(5000)
        txt=page.evaluate("()=>document.body?document.body.innerText.slice(0,800):''")
        print(i*5+5,"s URL",page.url,"\n",txt.replace("\n"," | ")[:500],flush=True)
        if "x.com" in page.url or "twitter" in page.url:
            break
    page.screenshot(path=os.path.join(OUT,"vm-login-probe.png"))
    ctx.close()
