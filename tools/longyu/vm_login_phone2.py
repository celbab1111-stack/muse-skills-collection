import os
from playwright.sync_api import sync_playwright
PROFILE=os.path.expanduser("~/workspace/longyu-profile")
OUT=os.path.expanduser("~/workspace/tools/longyu/runs")
with sync_playwright() as p:
    ctx=p.chromium.launch_persistent_context(PROFILE,headless=True,
        executable_path=os.path.expanduser("~/.cache/ms-playwright/chromium-1259/chrome-linux64/chrome"),
        proxy={"server":"http://127.0.0.1:8890"},ignore_https_errors=True,
        viewport={"width":1280,"height":900},
        user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        args=["--no-sandbox","--disable-dev-shm-usage"])
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("https://mine.longyu.network/mine",timeout=60000,wait_until="domcontentloaded")
    page.wait_for_timeout(6000)
    print("start",page.url,flush=True)
    try:
        page.get_by_text("Continue with X").first.click(timeout=10000)
    except Exception as e:
        print("no continue btn",str(e)[:200],flush=True)
    for i in range(10):
        page.wait_for_timeout(5000)
        try:
            txt=page.evaluate("()=>document.body?document.body.innerText.slice(0,900):''")
        except Exception:
            txt="(navigating)"
        print((i+1)*5,"s URL",page.url[:140],"\n",txt.replace("\n"," | ")[:600],flush=True)
        if "mine.longyu" in page.url and "sign-in" not in page.url:
            break
    page.screenshot(path=os.path.join(OUT,"vm-login-phone.png"))
    ctx.close()
