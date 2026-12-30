#!/usr/bin/env python3
"""Alas del Vendaval (alasdelvenda.com) — VM-only inspection tool.

Persistent Chromium profile in the VM, egress via local relay 127.0.0.1:8888.
Modes:
  inspect [url]   Open page, dump title/url/visible text/links/buttons/inputs,
                  save screenshot + JSON report. No login, no clicks.
Safety: never fills credentials, never connects wallet, never pays/deposits.
"""
import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

PROFILE = Path.home() / "workspace/alasdelvenda-persistent-profile"
OUT = Path.home() / "workspace/tools/alasdelvenda"
PROXY = {"server": "http://127.0.0.1:8888"}
DEFAULT_URL = "https://alasdelvenda.com/"


def chromium_exe():
    cands = sorted((Path.home() / ".cache/ms-playwright").glob(
        "chromium-*/chrome-linux64/chrome"))
    return str(cands[-1]) if cands else None


def inspect(url: str) -> dict:
    PROFILE.mkdir(parents=True, exist_ok=True)
    report = {"url_requested": url, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            str(PROFILE),
            headless=True,
            executable_path=chromium_exe(),
            proxy=PROXY,
            ignore_https_errors=True,
            args=["--no-sandbox"],
            viewport={"width": 1280, "height": 800},
            locale="es-ES",
        )
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            resp = page.goto(url, wait_until="domcontentloaded", timeout=45000)
            report["status"] = resp.status if resp else None
        except Exception as e:
            report["goto_error"] = f"{type(e).__name__}: {e}"
        page.wait_for_timeout(6000)
        report["url_final"] = page.url
        report["title"] = page.title()
        try:
            report["body_text"] = page.evaluate(
                "() => (document.body ? document.body.innerText : '').slice(0, 8000)"
            )
        except Exception as e:
            report["body_text_error"] = str(e)
        try:
            report["links"] = page.evaluate(
                """() => Array.from(document.querySelectorAll('a')).slice(0,80).map(a => ({
                    text: (a.innerText||'').trim().slice(0,120), href: a.href}))"""
            )
            report["buttons"] = page.evaluate(
                """() => Array.from(document.querySelectorAll('button,[role=button],input[type=submit]'))
                    .slice(0,80).map(b => (b.innerText||b.value||'').trim().slice(0,120))"""
            )
            report["inputs"] = page.evaluate(
                """() => Array.from(document.querySelectorAll('input')).slice(0,40).map(i => ({
                    type: i.type, name: i.name, placeholder: i.placeholder}))"""
            )
            report["iframes"] = page.evaluate(
                "() => Array.from(document.querySelectorAll('iframe')).map(f => f.src).slice(0,20)"
            )
        except Exception as e:
            report["dom_error"] = str(e)
        shot = OUT / "inspect.png"
        try:
            page.screenshot(path=str(shot))
            report["screenshot"] = str(shot)
        except Exception as e:
            report["screenshot_error"] = str(e)
        ctx.close()
    (OUT / "inspect.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    return report


def register_view() -> dict:
    """Open account page, switch to Indonesia + Registrarse tab. No submit."""
    PROFILE.mkdir(parents=True, exist_ok=True)
    report = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            str(PROFILE), headless=True, executable_path=chromium_exe(),
            proxy=PROXY, ignore_https_errors=True, args=["--no-sandbox"],
            viewport={"width": 1280, "height": 800}, locale="id-ID",
        )
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            page.goto(DEFAULT_URL, wait_until="commit", timeout=45000)
        except Exception as e:
            report["goto_error"] = f"{type(e).__name__}: {e}"
        page.wait_for_timeout(8000)
        def click_visible(label):
            try:
                return _click_visible(label)
            except Exception:
                page.wait_for_timeout(3000)
                return False

        def _click_visible(label):
            return page.evaluate(
                """(label) => {
                    const els = Array.from(document.querySelectorAll(
                        'button,[role=button],a,li,div,span'));
                    const el = els.find(e => e.getBoundingClientRect().width > 0 &&
                        (e.innerText||'').trim() === label);
                    if (!el) return false;
                    el.click();
                    return true;
                }""", label)

        for label in ("Español", "Indonesia"):
            ok = click_visible(label)
            report[f"clicked_{label}"] = ok
            page.wait_for_timeout(1500)
        for label in ("Registrarse", "Daftar", "Register", "Registrasi", "Mendaftar"):
            if click_visible(label):
                page.wait_for_timeout(1500)
                report["register_tab"] = label
                break
        report["url_final"] = page.url
        report["title"] = page.title()
        report["body_text"] = page.evaluate(
            "() => (document.body ? document.body.innerText : '').slice(0, 8000)")
        report["visible_inputs"] = page.evaluate(
            """() => Array.from(document.querySelectorAll('input'))
                .filter(i => i.offsetParent !== null)
                .map(i => ({type: i.type, name: i.name, placeholder: i.placeholder,
                            required: i.required}))""")
        report["buttons"] = page.evaluate(
            """() => Array.from(document.querySelectorAll('button,[role=button]'))
                .filter(b => b.offsetParent !== null)
                .map(b => (b.innerText||'').trim().slice(0,120))""")
        shot = OUT / "register.png"
        try:
            page.screenshot(path=str(shot), timeout=15000)
            report["screenshot"] = str(shot)
        except Exception as e:
            report["screenshot_error"] = type(e).__name__
        ctx.close()
    (OUT / "register.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "inspect"
    if mode == "inspect":
        url = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_URL
        print(json.dumps(inspect(url), ensure_ascii=False, indent=2))
    elif mode == "register-view":
        print(json.dumps(register_view(), ensure_ascii=False, indent=2))
    else:
        print(f"mode tidak dikenal: {mode}", file=sys.stderr)
        sys.exit(2)
