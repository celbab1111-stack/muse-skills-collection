import os,sys
from playwright.sync_api import sync_playwright
PROFILE=os.path.expanduser("~/workspace/telegram-persistent-profile")
OUT=os.path.expanduser("~/workspace/tools/longyu/runs")
target=sys.argv[1] if len(sys.argv)>1 else "LongyuNetwork_chat"
with sync_playwright() as p:
    ctx=p.chromium.launch_persistent_context(PROFILE,headless=True,
        proxy={"server":"http://127.0.0.1:8888"},ignore_https_errors=True,
        viewport={"width":1280,"height":900},args=["--no-sandbox","--disable-dev-shm-usage"])
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(f"https://web.telegram.org/k/#@{target}",timeout=60000,wait_until="domcontentloaded")
    page.wait_for_timeout(12000)
    txt=page.evaluate("()=>document.body?document.body.innerText.slice(0,2000):''")
    print("URL",page.url,"\nTEXT---\n",txt,"\n---",flush=True)
    page.screenshot(path=os.path.join(OUT,"tg-join-before.png"))
    # click Join / Gabung / Subscribe if present
    for label in ["Join Group","Join Channel","JOIN GROUP","JOIN CHANNEL","Gabung","Join","Subscribe","SUBSCRIBE"]:
        try:
            loc=page.get_by_text(label,exact=False).last
            if loc.is_visible(timeout=2000):
                print("clicking",label,flush=True)
                loc.click(timeout=5000)
                page.wait_for_timeout(6000)
                break
        except Exception as e:
            print("no",label,type(e).__name__,flush=True)
    txt=page.evaluate("()=>document.body?document.body.innerText.slice(0,2000):''")
    print("AFTER URL",page.url,"\nTEXT---\n",txt,"\n---",flush=True)
    page.screenshot(path=os.path.join(OUT,"tg-join-after.png"))
    ctx.close()
