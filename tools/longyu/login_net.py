import os
from playwright.sync_api import sync_playwright
PROFILE=os.path.expanduser("~/workspace/longyu-profile")
with sync_playwright() as p:
    ctx=p.chromium.launch_persistent_context(PROFILE, headless=True,
        proxy={"server":"http://127.0.0.1:8888"}, ignore_https_errors=True,
        viewport={"width":1280,"height":900},
        user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        args=["--no-sandbox","--disable-dev-shm-usage"])
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on("request", lambda r: print("REQ",r.method,r.url[:160],flush=True) if "longyu" in r.url and "_expo" not in r.url and "fonts" not in r.url else None)
    page.on("response", lambda r: print("RES",r.status,r.url[:160],flush=True) if "api.longyu" in r.url else None)
    page.on("requestfailed", lambda r: print("FAIL",r.method,r.url[:160],r.failure,flush=True))
    page.on("console", lambda m: print("CONSOLE",m.type,m.text[:300],flush=True))
    page.goto("https://mine.longyu.network/mine",timeout=60000,wait_until="domcontentloaded")
    page.wait_for_timeout(6000)
    print("clicking Continue with X",flush=True)
    page.get_by_text("Continue with X").first.click(timeout=10000)
    for i in range(6):
        page.wait_for_timeout(10000)
        txt=page.evaluate("()=>document.body?document.body.innerText.slice(0,800):''")
        print(f"t+{(i+1)*10}s URL {page.url}\n{txt}\n---",flush=True)
        if "x.com" in page.url or "twitter" in page.url:
            break
    page.screenshot(path=os.path.expanduser("~/workspace/tools/longyu/runs/login-net.png"))
    ctx.close()
