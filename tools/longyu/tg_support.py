import os
from playwright.sync_api import sync_playwright
PROFILE=os.path.expanduser("~/workspace/telegram-persistent-profile")
OUT=os.path.expanduser("~/workspace/tools/longyu/runs")
MSG=("Hi admins, bug report: the dashboard task \"Follow LONGYU on X\" can never be verified for my account "
"(X @celbab1111, handle miner_rzalpgnt). Every Verify returns exactly: \"X can't be reached right now. Try again in a minute.\" "
"It has failed since 21 Dec ~02:00 WIB (UTC+7), 20+ attempts. I already follow @LongyuNetwork (profile shows Following), "
"refreshed, signed in again, unfollowed and followed again, tried another browser — same error. Other X tasks verify fine "
"(repost/like/comment Done, Post your invite verified today), so only the follow check fails. "
"From the open-source API (apps/api/src/services/x-follows.ts) the follow check uses twitterapi.io and throws XUnavailable "
"when it does not answer — please check that upstream key/credits. Thank you!")
with sync_playwright() as p:
    ctx=p.chromium.launch_persistent_context(PROFILE,headless=True,
        executable_path=os.path.expanduser("~/.cache/ms-playwright/chromium-1259/chrome-linux64/chrome"),
        proxy={"server":"http://127.0.0.1:8888"},ignore_https_errors=True,
        viewport={"width":1280,"height":900},args=["--no-sandbox","--disable-dev-shm-usage"])
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("https://web.telegram.org/k/#@LongyuNetwork_Official",timeout=60000,wait_until="domcontentloaded")
    page.wait_for_timeout(25000)
    if len(page.evaluate("()=>document.body?document.body.innerText:''"))<200:
        print("blank, reloading",flush=True)
        page.reload(timeout=60000,wait_until="domcontentloaded")
        page.wait_for_timeout(25000)
    print("URL",page.url,flush=True)
    print("TAIL---\n",page.evaluate("()=>document.body?document.body.innerText.slice(-1200):''"),"\n---",flush=True)
    page.screenshot(path=os.path.join(OUT,"tg-support-open.png"))
    if page.locator("div.input-message-input[contenteditable='true']").last.is_visible(timeout=3000):
        print("chat already open",flush=True)
        box=page.locator("div.input-message-input[contenteditable='true']").last
        box.click(timeout=8000)
        page.keyboard.insert_text(MSG)
        page.wait_for_timeout(1500)
        page.screenshot(path=os.path.join(OUT,"tg-support-typed.png"))
        page.keyboard.press("Enter")
        page.wait_for_timeout(8000)
        print("TAIL---\n",page.evaluate("()=>document.body?document.body.innerText.slice(-1500):''"),"\n---",flush=True)
        page.screenshot(path=os.path.join(OUT,"tg-support-sent.png"))
        ctx.close()
        raise SystemExit(0)
    page.keyboard.press("Escape")
    page.wait_for_timeout(1000)
    search=page.locator("input.input-search-input, div.input-search input").first
    print("search visible",search.is_visible(timeout=5000),flush=True)
    search.click(timeout=5000)
    page.keyboard.insert_text("LongyuNetwork_chat")
    page.wait_for_timeout(6000)
    print("SEARCH TAIL---\n",page.evaluate("()=>document.body?document.body.innerText.slice(0,1500):''"),"\n---",flush=True)
    page.screenshot(path=os.path.join(OUT,"tg-support-search.png"))
    # click first result row containing Longyu
    rows=page.locator("a.chatlist-chat, div.chatlist-chat")
    print("rows",rows.count(),flush=True)
    clicked=False
    for i in range(min(rows.count(),10)):
        t=rows.nth(i).inner_text(timeout=3000)
        print("row",i,t[:120].replace("\n"," | "),flush=True)
        if "Longyu" in t:
            rows.nth(i).click(timeout=5000); clicked=True; break
    if not clicked:
        el=page.get_by_text("Longyu Network Chat",exact=True).first
        print("global result visible",el.is_visible(timeout=5000),flush=True)
        el.click(timeout=5000); clicked=True
    print("clicked",clicked,flush=True)
    page.wait_for_timeout(8000)
    print("CHAT TAIL---\n",page.evaluate("()=>document.body?document.body.innerText.slice(-1200):''"),"\n---",flush=True)
    page.screenshot(path=os.path.join(OUT,"tg-support-chat.png"))
    box=page.locator("div.input-message-input[contenteditable='true']").last
    print("input visible",box.is_visible(timeout=8000),flush=True)
    box.click(timeout=8000)
    page.keyboard.insert_text(MSG)
    page.wait_for_timeout(1500)
    page.screenshot(path=os.path.join(OUT,"tg-support-typed.png"))
    page.keyboard.press("Enter")
    page.wait_for_timeout(8000)
    txt=page.evaluate("()=>document.body?document.body.innerText.slice(-1500):''")
    print("TAIL---\n",txt,"\n---",flush=True)
    page.screenshot(path=os.path.join(OUT,"tg-support-sent.png"))
    ctx.close()
