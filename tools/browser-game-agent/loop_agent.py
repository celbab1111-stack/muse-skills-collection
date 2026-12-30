#!/usr/bin/env python3
"""Agen browser main game versi kita.

Loop: screenshot -> model vision memutuskan SATU tindakan JSON ->
klik/tombol -> screenshot lagi. Instruksi user umum saja, misalnya
"Mainkan game ini." Model diganti lewat config.json (satu tempat):
backend gemini-vision (wrapper Secure Vault, kunci tidak menyentuh
file) atau router (ai-free-router teks). Memori cara: urutan tindakan
berhasil disimpan per domain; --replay memutar ulang tanpa LLM.
"""
import json, os, re, subprocess, sys, time
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).parent
CONFIG = json.loads((HERE / "config.json").read_text()) if (HERE / "config.json").exists() else {}
GEMINI = Path.home() / "workspace/custom-connectors/custom.gemini/bin/gemini.py"
ROUTER = Path.home() / "workspace/tools/ai-free-router/router.py"
CHROME = str(Path.home() / ".cache/ms-playwright/chromium-1259/chrome-linux64/chrome")

def ask_model(prompt, shot=None):
    backend = CONFIG.get("backend", "gemini-vision")
    env = dict(os.environ, GEMINI_MODEL=CONFIG.get("model", "gemini-3.1-flash-lite"))
    if backend == "gemini-vision" and shot:
        cmd = [sys.executable, str(GEMINI), "generate-image", shot, prompt]
    elif backend == "gemini-vision":
        cmd = [sys.executable, str(GEMINI), "generate", prompt]
    else:
        cmd = [sys.executable, str(ROUTER), "ask", prompt]
        env = dict(os.environ)
    models = [CONFIG.get("model", "gemini-3.1-flash-lite")] + CONFIG.get("fallback_models", [])
    last = ""
    for model in models:
        env = dict(os.environ, GEMINI_MODEL=model)
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300, env=env)
        out = (proc.stdout or "").strip()
        if proc.returncode == 0 and out:
            return out
        last = (proc.stderr or out)[:300]
        time.sleep(3)
    raise RuntimeError(f"semua model gagal: {last}")

def parse_action(text):
    start = text.find("{")
    while start != -1:
        for end in range(len(text), start, -1):
            try:
                obj = json.loads(text[start:end])
            except Exception:
                continue
            if isinstance(obj, dict) and obj.get("action") in ("click", "key", "wait", "done"):
                return obj
            break
        start = text.find("{", start + 1)
    m = re.search(r'"action"\s*:\s*"(click|key|wait|done)"', text)
    if m:
        act = {"action": m.group(1), "reason": "diperbaiki dari JSON rusak"}
        xm = re.search(r'"?x"?\s*:\s*(\d+)', text); ym = re.search(r'"?y"?\s*:\s*(\d+)', text)
        km = re.search(r'"key"\s*:\s*"([^"]+)"', text)
        if xm: act["x"] = int(xm.group(1))
        if ym: act["y"] = int(ym.group(1))
        if km: act["key"] = km.group(1)
        if act["action"] != "click" or ("x" in act and "y" in act):
            return act
    return None

def main():
    url = sys.argv[1]
    task = sys.argv[2] if len(sys.argv) > 2 else "Mainkan game ini."
    max_steps = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    replay = "--replay" in sys.argv
    mem_file = HERE / "memory" / (urlparse(url).netloc + "-loop.json")
    from playwright.sync_api import sync_playwright
    steps, t0 = [], time.time()
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, executable_path=CHROME,
                              args=["--no-sandbox", "--proxy-server=http://127.0.0.1:8888"])
        ctx = b.new_context(viewport={"width": 900, "height": 1000}, ignore_https_errors=True)
        pg = ctx.new_page()
        for attempt in range(3):
            try:
                pg.goto(url, timeout=90000, wait_until="domcontentloaded"); break
            except Exception:
                if attempt == 2: raise
                pg.wait_for_timeout(5000)
        pg.wait_for_timeout(4000)
        replay_actions = []
        if replay and mem_file.exists():
            replay_actions = [s["action"] for s in json.loads(mem_file.read_text())["steps"]]
            print(f"putar ulang memori: {len(replay_actions)} tindakan, tanpa LLM")
        for i in range(max_steps):
            shot = f"/tmp/loop-{i}.png"
            pg.screenshot(path=shot)
            try:
                from PIL import Image, ImageDraw
                im = Image.open(shot).convert("RGB"); d = ImageDraw.Draw(im)
                for gx in range(0, 901, 100):
                    d.line([(gx, 0), (gx, 1000)], fill=(255, 0, 0), width=1); d.text((gx + 2, 2), str(gx), fill=(255, 0, 0))
                for gy in range(0, 1001, 100):
                    d.line([(0, gy), (900, gy)], fill=(255, 0, 0), width=1); d.text((2, gy + 2), str(gy), fill=(255, 0, 0))
                shot = f"/tmp/loop-{i}-grid.png"; im.save(shot)
            except Exception:
                pass
            if i < len(replay_actions):
                act = replay_actions[i]
            else:
                hist = "; ".join(f"{s['action'].get('action')} {s['action'].get('key','')} ({s['action'].get('reason','')[:40]})" for s in steps[-5:])
                prompt = (f"Instruksi user: {task}\nIni screenshot browser 900x1000 dengan grid merah berlabel koordinat tiap 100 piksel; pakai label itu untuk x,y. "
                          f"Langkah sebelumnya: {hist or 'belum ada'}.\n"
                          "Putuskan SATU tindakan berikutnya. Balas HANYA JSON: "
                          '{"action":"click","x":<0-900>,"y":<0-1000>,"reason":"..."} atau '
                          '{"action":"key","key":"ArrowLeft|ArrowRight|ArrowUp|ArrowDown|Enter|Space","reason":"..."} atau '
                          '{"action":"wait","reason":"..."} atau {"action":"done","reason":"..."}')
                reply = ask_model(prompt, shot)
                act = parse_action(reply)
                if not act:
                    print(f"langkah {i}: model tidak memberi tindakan valid: {reply[:200]}")
                    break
            if act["action"] == "click" and i >= len(replay_actions):
                # grounding tahap 2: crop zoom di sekitar titik kasar
                try:
                    from PIL import Image, ImageDraw
                    im0 = Image.open(f"/tmp/loop-{i}.png").convert("RGB")
                    cx, cy = int(act["x"]), int(act["y"])
                    x0, y0 = max(0, cx - 200), max(0, cy - 150)
                    crop = im0.crop((x0, y0, min(900, x0 + 400), min(1000, y0 + 300))).resize((800, 600))
                    d = ImageDraw.Draw(crop)
                    for gx in range(0, 801, 100):
                        d.line([(gx, 0), (gx, 600)], fill=(255, 0, 0)); d.text((gx + 2, 2), str(x0 + gx // 2), fill=(255, 0, 0))
                    for gy in range(0, 601, 100):
                        d.line([(0, gy), (800, gy)], fill=(255, 0, 0)); d.text((2, gy + 2), str(y0 + gy // 2), fill=(255, 0, 0))
                    crop.save("/tmp/crop-refine.png")
                    reply2 = ask_model(
                        f"Crop zoom screenshot, grid merah berlabel koordinat asli. Target klik: {act.get('reason','')}. "
                        'Di koordinat asli x,y berapa tepatnya target itu? Balas HANYA JSON {"x":<angka>,"y":<angka>}',
                        "/tmp/crop-refine.png")
                    m = re.search(r'"?x"?\s*:\s*(\d+).*?"?y"?\s*:\s*(\d+)', reply2, re.S)
                    if m:
                        act = dict(act, x=int(m.group(1)), y=int(m.group(2)), refined=True)
                except Exception as e:
                    print(f"refine gagal: {e}")
            print(f"langkah {i}: {act}")
            if act["action"] == "click":
                pg.mouse.click(float(act["x"]), float(act["y"]))
            elif act["action"] == "key":
                pg.keyboard.press(act["key"])
            elif act["action"] == "done":
                steps.append({"action": act, "shot": shot})
                break
            pg.wait_for_timeout(1200)
            steps.append({"action": act, "shot": shot})
        pg.screenshot(path="/tmp/loop-final.png")
        title = pg.title()
        b.close()
    result = {"url": url, "task": task, "backend": CONFIG, "duration_s": round(time.time() - t0, 1),
              "title": title, "steps": steps, "replay": replay}
    mem_file.parent.mkdir(exist_ok=True)
    if not replay:
        mem_file.write_text(json.dumps(result, indent=2))
    print(json.dumps({k: result[k] for k in ("duration_s", "title", "replay")}, indent=2))
    print(f"langkah tercatat: {len(steps)}, memori: {mem_file}")

if __name__ == "__main__":
    main()
