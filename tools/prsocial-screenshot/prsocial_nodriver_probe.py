#!/usr/bin/env python3
"""Probe: can nodriver (raw CDP) pass pr.social login Turnstile from VM?
Opens login page via relay proxy, waits, reports Turnstile token length
and visible form fields. Never fills credentials."""
import asyncio, json, sys
import nodriver as uc

async def main():
    browser = await uc.start(
        headless=False,
        browser_executable_path="/home/hatch/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome",
        browser_args=["--proxy-server=http://127.0.0.1:8888", "--no-sandbox",
                      "--disable-dev-shm-usage", "--window-size=1100,850"],
        user_data_dir="/home/hatch/workspace/prsocial-nodriver-profile",
    )
    try:
        page = await browser.get("https://pr.social/login")
        for wait in (8, 10, 15):
            await asyncio.sleep(wait)
            info = await page.evaluate("""(() => {
              const t = document.querySelector('[name="cf-turnstile-response"]');
              const inputs = [...document.querySelectorAll('input')].map(i => i.type + ':' + (i.name||i.placeholder||''));
              const btns = [...document.querySelectorAll('button')].map(b => b.innerText.trim()).filter(Boolean);
              return {url: location.href, title: document.title,
                      token_len: t ? t.value.length : -1, inputs, btns: btns.slice(0,8),
                      text: document.body.innerText.slice(0,300)};
            })()""")
            if isinstance(info, list):
                info = {k: (v.get("value") if isinstance(v, dict) else v) for k, v in info}
            print(json.dumps(info, ensure_ascii=False, default=str))
            if info and (info.get("token_len") or 0) > 0:
                break
        await page.save_screenshot("/home/hatch/workspace/tools/prsocial-screenshot/shots/vm-nodriver-login.png")
        print("shot saved")
    finally:
        browser.stop()

if __name__ == "__main__":
    uc.loop().run_until_complete(main())
