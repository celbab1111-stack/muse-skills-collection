import os, json
from datetime import datetime
from playwright.sync_api import sync_playwright
PROFILE=os.path.expanduser("~/workspace/longyu-profile")
OUT=os.path.expanduser("~/workspace/tools/longyu/runs")
stamp=datetime.now().strftime("%Y%m%d-%H%M%S")
def dump(page,label):
    try:
        txt=page.evaluate("()=>document.body?document.body.innerText.slice(0,2500):''")
    except Exception as e:
        txt=f"<eval error {e}>"
    print(f"[{label}] URL {page.url} TITLE {page.title()}\nTEXT---\n{txt}\n---",flush=True)
    try:
        btns=page.evaluate("()=>[...document.querySelectorAll('button,a,input')].slice(0,60).map(e=>(e.innerText||e.value||e.placeholder||e.getAttribute('aria-label')||'').trim().slice(0,90)).filter(Boolean)")
        print("CONTROLS",json.dumps(btns,ensure_ascii=False),flush=True)
    except Exception as e:
        print("controls error",e,flush=True)
    page.screenshot(path=os.path.join(OUT,f"login-{label}-{stamp}.png"))
with sync_playwright() as p:
    ctx=p.chromium.launch_persistent_context(PROFILE, headless=True,
        proxy={"server":"http://127.0.0.1:8888"}, ignore_https_errors=True,
        viewport={"width":1280,"height":900},
        user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        args=["--no-sandbox","--disable-dev-shm-usage"])
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("https://mine.longyu.network/mine",timeout=60000,wait_until="domcontentloaded")
    page.wait_for_timeout(6000)
    dump(page,"before")
    # click Continue with X, watch for popup
    try:
        with ctx.expect_page(timeout=15000) as pop:
            page.get_by_text("Continue with X").first.click(timeout=10000)
        page2=pop.value
        page2.wait_for_timeout(8000)
        dump(page2,"popup")
        page=page2
    except Exception as e:
        print("no popup / click nav:",type(e).__name__,str(e)[:300],flush=True)
        page.wait_for_timeout(8000)
        dump(page,"after-click")
    # keep context a bit for any redirect chain
    page.wait_for_timeout(5000)
    dump(page,"final")
    ctx.close()
