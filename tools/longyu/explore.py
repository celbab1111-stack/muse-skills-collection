import os, json
from datetime import datetime
from playwright.sync_api import sync_playwright
PROFILE=os.path.expanduser("~/workspace/longyu-profile")
OUT=os.path.expanduser("~/workspace/tools/longyu/runs")
stamp=datetime.now().strftime("%Y%m%d-%H%M%S")
with sync_playwright() as p:
    ctx=p.chromium.launch_persistent_context(PROFILE, headless=True,
        executable_path=os.path.expanduser("~/.cache/ms-playwright/chromium-1259/chrome-linux64/chrome"),
        proxy={"server":"http://127.0.0.1:8888"}, ignore_https_errors=True,
        viewport={"width":1280,"height":900},
        user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        args=["--no-sandbox","--disable-dev-shm-usage"])
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    for url in ["https://mine.longyu.network/mine","https://mine.longyu.network/"]:
        try:
            r=page.goto(url, timeout=60000, wait_until="domcontentloaded")
            print("GOTO",url,"status",r.status if r else None,"final",page.url,"title",page.title(),flush=True)
            page.wait_for_timeout(8000)
            txt=page.evaluate("()=>document.body?document.body.innerText.slice(0,3000):''")
            print("TEXT---\n",txt,"\n---",flush=True)
            btns=page.evaluate("()=>[...document.querySelectorAll('button,a,input')].slice(0,60).map(e=>(e.innerText||e.value||e.placeholder||e.getAttribute('aria-label')||'').trim().slice(0,80)).filter(Boolean)")
            print("CONTROLS",json.dumps(btns,ensure_ascii=False),flush=True)
            if txt.strip():
                break
        except Exception as e:
            print("ERROR",url,type(e).__name__,str(e)[:400],flush=True)
    page.screenshot(path=os.path.join(OUT,f"explore-{stamp}.png"))
    print("SHOT",os.path.join(OUT,f"explore-{stamp}.png"))
    ctx.close()
