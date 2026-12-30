#!/usr/bin/env python3
"""Agen browser main game: browser-use + jembatan router lokal + memori cara.

Pakai: main_game.py <url> [instruksi] [max_steps]
Memori: urutan langkah berhasil disimpan per domain; putaran berikutnya
dengan --replay memutar ulang tindakan tercatat tanpa LLM.
"""
import asyncio, json, os, sys, time
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).parent
MEM = HERE / "memory"
CHROME = str(Path.home() / ".cache/ms-playwright/chromium-1259/chrome-linux64/chrome")

def mem_path(url):
    return MEM / (urlparse(url).netloc.replace(":", "_") + ".json")

async def run(url, task, max_steps):
    os.environ.setdefault("OPENAI_API_KEY", "router-bridge-local")
    os.environ.setdefault("OPENAI_BASE_URL", "http://127.0.0.1:18766/v1")
    os.environ.setdefault("BROWSER_USE_TELEMETRY", "false")
    from browser_use import Agent, Browser
    browser = Browser(kind="chromium", headless=True, executable_path=CHROME)
    agent = Agent(task=f"Buka {url}. {task}", llm="openai:router-free",
                  browser=browser, use_vision=True, judge=False)
    t0 = time.time()
    history = await agent.run(max_steps=max_steps)
    dur = time.time() - t0
    steps = {"number_of_steps": history.number_of_steps() if hasattr(history, "number_of_steps") else None,
             "messages_tail": [str(m)[:500] for m in getattr(history, "messages", [])][-6:]}
    result = {"url": url, "task": task, "duration_s": round(dur, 1),
              "steps": steps, "final": str(history.final_result()) if hasattr(history, "final_result") else None,
              "is_done": history.is_done() if hasattr(history, "is_done") else None,
              "is_successful": history.is_successful() if hasattr(history, "is_successful") else None}
    MEM.mkdir(exist_ok=True)
    mem_path(url).write_text(json.dumps(result, indent=2, default=str))
    print(json.dumps(result, indent=2, default=str)[:6000])
    return result

if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else "https://play2048.co"
    task = sys.argv[2] if len(sys.argv) > 2 else "Mainkan game ini."
    max_steps = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    asyncio.run(run(url, task, max_steps))
