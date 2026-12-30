#!/usr/bin/env python3
"""Alat screenshot bukti pr.social: buka URL di profil persisten VM, screenshot full-page/viewport, verifikasi teks wajib terlihat."""
import argparse, asyncio, json, sys
from pathlib import Path
from playwright.async_api import async_playwright

BASE = Path(__file__).parent
PROFILE = BASE / "profile"
SHOTS = BASE / "shots"
PROXY = "http://127.0.0.1:8888"

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--out", default=None)
    ap.add_argument("--must-see", action="append", default=[], help="teks yang wajib terlihat di halaman, bisa diulang")
    ap.add_argument("--wait", type=float, default=5)
    ap.add_argument("--width", type=int, default=430)
    ap.add_argument("--height", type=int, default=932)
    a = ap.parse_args()
    SHOTS.mkdir(exist_ok=True)
    out = Path(a.out) if a.out else SHOTS / "shot.png"
    async with async_playwright() as p:
        ctx = await p.chromium.launch_persistent_context(
            str(PROFILE), headless=True, proxy={"server": PROXY},
            ignore_https_errors=True, viewport={"width": a.width, "height": a.height},
            args=["--no-sandbox"])
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()
        await page.goto(a.url, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_timeout(int(a.wait * 1000))
        text = await page.evaluate("document.body ? document.body.innerText : ''")
        await page.screenshot(path=str(out))
        result = {"url": page.url, "title": await page.title(), "shot": str(out),
                  "bytes": out.stat().st_size,
                  "must_see": {t: (t.lower() in text.lower()) for t in a.must_see}}
        await ctx.close()
    print(json.dumps(result, ensure_ascii=False))
    if a.must_see and not all(result["must_see"].values()):
        sys.exit(2)

if __name__ == "__main__":
    asyncio.run(main())
