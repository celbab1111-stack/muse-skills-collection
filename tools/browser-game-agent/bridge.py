#!/usr/bin/env python3
"""Jembatan lokal OpenAI-compatible -> ai-free-router (teks saja).

Bind 127.0.0.1 saja. Kunci LLM tidak pernah menyentuh file ini:
router.py memanggil wrapper Secure Vault di prosesnya sendiri.
Tool calling: tools diteruskan sebagai teks ke model, model diminta
membalas JSON {"tool": nama, "args": {...}}, jembatan mengubahnya
jadi tool_calls OpenAI. Gambar (vision) dibuang dengan catatan,
karena router saat ini teks saja.
"""
import base64, json, os, subprocess, sys, tempfile, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROUTER = Path.home() / "workspace/tools/ai-free-router/router.py"
PORT = 18766

def flatten(messages):
    parts = []
    for m in messages:
        role = m.get("role", "user")
        content = m.get("content", "")
        if isinstance(content, list):
            texts = []
            for c in content:
                if isinstance(c, dict) and c.get("type") in ("text", "input_text"):
                    texts.append(c.get("text", ""))
                elif isinstance(c, dict) and "image" in str(c.get("type", "")):
                    texts.append("[gambar tidak diteruskan: router teks saja]")
            content = "\n".join(texts)
        if m.get("tool_calls"):
            content = (content or "") + "\n[tool_calls sebelumnya: " + json.dumps(m["tool_calls"])[:2000] + "]"
        parts.append(f"[{role}]\n{content}")
    return "\n\n".join(parts)

GEMINI = Path.home() / "workspace/custom-connectors/custom.gemini/bin/gemini.py"

def ask_vision(prompt, image_b64):
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as fh:
        fh.write(base64.b64decode(image_b64)); path = fh.name
    try:
        proc = subprocess.run([sys.executable, str(GEMINI), "generate-image", path, prompt],
                              capture_output=True, text=True, timeout=300)
    finally:
        os.unlink(path)
    out = (proc.stdout or "").strip()
    if proc.returncode != 0 or not out:
        raise RuntimeError(f"vision gagal rc={proc.returncode}: {(proc.stderr or out)[:400]}")
    return out

def extract_image(messages):
    for m in reversed(messages):
        content = m.get("content", "")
        if isinstance(content, list):
            for c in content:
                if isinstance(c, dict):
                    url = (c.get("image_url") or {}).get("url", "") if isinstance(c.get("image_url"), dict) else ""
                    if url.startswith("data:image") and "," in url:
                        return url.split(",", 1)[1]
    return None

def ask_router(prompt):
    proc = subprocess.run([sys.executable, str(ROUTER), "ask", prompt],
                          capture_output=True, text=True, timeout=300)
    out = (proc.stdout or "").strip()
    if proc.returncode != 0 or not out:
        raise RuntimeError(f"router gagal rc={proc.returncode}: {(proc.stderr or out)[:400]}")
    return out

def parse_tool(text, tools):
    names = {t.get("function", {}).get("name") for t in tools or []}
    start = text.find("{")
    while start != -1:
        for end in range(len(text), start, -1):
            try:
                obj = json.loads(text[start:end])
            except Exception:
                continue
            if isinstance(obj, dict) and obj.get("tool") in names:
                return obj["tool"], obj.get("args") or {}
            break
        start = text.find("{", start + 1)
    return None, None

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.rstrip("/").endswith("/models"):
            self.reply({"object": "list", "data": [{"id": "router-free", "object": "model"}]})
        else:
            self.reply({"ok": True, "service": "router-bridge"})

    def do_POST(self):
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            messages = req.get("messages") or req.get("input") or []
            if isinstance(messages, str):
                messages = [{"role": "user", "content": messages}]
            tools = req.get("tools") or []
            prompt = flatten(messages)
            if tools:
                prompt += ("\n\n[tools tersedia]\n" + json.dumps(tools)[:8000] +
                           '\nBalas HANYA JSON: {"tool": "<nama tool>", "args": {...}}')
            img = extract_image(messages)
            text = ask_vision(prompt, img) if img else ask_router(prompt)
            name, args = parse_tool(text, tools)
            msg = {"role": "assistant", "content": None if name else text}
            finish = "stop"
            if name:
                msg["tool_calls"] = [{"id": "call_" + uuid.uuid4().hex[:12], "type": "function",
                                      "function": {"name": name, "arguments": json.dumps(args)}}]
                finish = "tool_calls"
            if req.get("stream"):
                cid = "chatcmpl-" + uuid.uuid4().hex[:12]
                delta = {"role": "assistant", "content": msg["content"]}
                if name:
                    delta = {"role": "assistant", "tool_calls": [{"index": 0, "id": msg["tool_calls"][0]["id"],
                             "type": "function", "function": msg["tool_calls"][0]["function"]}]}
                chunks = [
                    {"id": cid, "object": "chat.completion.chunk", "created": int(time.time()),
                     "model": req.get("model", "router-free"),
                     "choices": [{"index": 0, "delta": delta, "finish_reason": None}]},
                    {"id": cid, "object": "chat.completion.chunk", "created": int(time.time()),
                     "model": req.get("model", "router-free"),
                     "choices": [{"index": 0, "delta": {}, "finish_reason": finish}]},
                ]
                body = "".join(f"data: {json.dumps(c)}\n\n" for c in chunks) + "data: [DONE]\n\n"
                raw = body.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            self.reply({"id": "chatcmpl-" + uuid.uuid4().hex[:12], "object": "chat.completion",
                        "created": int(time.time()), "model": req.get("model", "router-free"),
                        "choices": [{"index": 0, "message": msg, "finish_reason": finish}],
                        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}})
        except Exception as e:
            self.reply({"error": {"message": str(e)[:500], "type": "bridge_error"}}, 502)

if __name__ == "__main__":
    print(f"bridge 127.0.0.1:{PORT} -> ai-free-router", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
