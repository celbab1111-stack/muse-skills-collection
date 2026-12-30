import os
from playwright.sync_api import sync_playwright
PROFILE=os.path.expanduser("~/workspace/telegram-persistent-profile")
OUT=os.path.expanduser("~/workspace/tools/longyu/runs")
def state(page,label):
    txt=page.evaluate("()=>document.body?document.body.innerText.slice(-1200):''")
    print(label,"URL",page.url,"\nTAIL---\n",txt,"\n---",flush=True)
with sync_playwright() as p:
    ctx=p.chromium.launch_persistent_context(PROFILE,headless=True,
        proxy={"server":"http://127.0.0.1:8888"},ignore_https_errors=True,
        viewport={"width":1280,"height":900},args=["--no-sandbox","--disable-dev-shm-usage"])
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("https://web.telegram.org/k/#@LongyuNetwork_BNB",timeout=60000,wait_until="domcontentloaded")
    page.wait_for_timeout(10000)
    join=page.get_by_text("JOIN",exact=True).last
    print("JOIN visible",join.is_visible(timeout=5000),flush=True)
    join.click(timeout=5000)
    page.wait_for_timeout(7000)
    state(page,"after group join")
    page.screenshot(path=os.path.join(OUT,"tg-channel-joined2.png"))
    # open forwarded channel header if present
    try:
        hdr=page.locator("text=Longyu Network").last
        print("fwd header visible",hdr.is_visible(timeout=3000),flush=True)
        hdr.click(timeout=5000)
        page.wait_for_timeout(8000)
        state(page,"channel view")
        page.screenshot(path=os.path.join(OUT,"tg-channel-view.png"))
        join2=page.get_by_text("JOIN",exact=True).last
        if join2.is_visible(timeout=3000):
            join2.click(timeout=5000)
            page.wait_for_timeout(7000)
            state(page,"after channel join")
            page.screenshot(path=os.path.join(OUT,"tg-channel-joined.png"))
        else:
            print("no JOIN in channel view (maybe already member or not channel)",flush=True)
    except Exception as e:
        print("channel step error",type(e).__name__,str(e)[:300],flush=True)
    ctx.close()
