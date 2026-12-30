#!/usr/bin/env python3
"""Responses API -> NVIDIA Chat Completions gateway (localhost only).
NVIDIA key stays in Secure Vault; upstream auth via surrogate exchange.
Local gateway token read from ~/.config/nvidia/agent.env (NVIDIA_GATEWAY_API_KEY)."""
import json, os, sys, time, uuid, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

MODEL = "nvidia/nemotron-3-ultra-550b-a55b"
MODELS = [MODEL, "minimaxai/minimax-m3.1-flash"]
PORT = 18765

def gateway_token():
    try:
        for line in open(os.path.expanduser("~/.config/nvidia/agent.env")):
            if line.startswith("NVIDIA_GATEWAY_API_KEY="):
                return line.strip().split("=",1)[1].strip("'\"")
    except FileNotFoundError:
        pass
    return None

def to_messages(req):
    msgs = []
    if req.get("instructions"):
        msgs.append({"role":"system","content":req["instructions"]})
    inp = req.get("input")
    if isinstance(inp, str):
        msgs.append({"role":"user","content":inp}); return msgs
    for item in inp or []:
        t = item.get("type")
        if t == "message" or "role" in item:
            role = item.get("role","user")
            if role == "developer": role = "system"
            parts = item.get("content")
            if isinstance(parts, str):
                text = parts
            else:
                text = "".join(p.get("text","") for p in (parts or []) if isinstance(p, dict))
            if text: msgs.append({"role":role,"content":text})
        elif t == "function_call":
            msgs.append({"role":"assistant","content":None,"tool_calls":[
                {"id":item.get("call_id") or item.get("id"),"type":"function",
                 "function":{"name":item.get("name"),"arguments":item.get("arguments") or "{}"}}]})
        elif t == "function_call_output":
            msgs.append({"role":"tool","tool_call_id":item.get("call_id"),"content":str(item.get("output") or "")})
    return msgs

def to_tools(req):
    out=[]
    for tool in req.get("tools") or []:
        if tool.get("type") == "function":
            out.append({"type":"function","function":{
                "name":tool.get("name"),"description":tool.get("description") or "",
                "parameters":tool.get("parameters") or {"type":"object","properties":{}}}})
    return out or None

def upstream_chat(body):
    body = dict(body)
    if body.get("model") not in MODELS:
        body["model"] = MODEL
    body.pop("stream", None)
    r = urllib.request.Request("https://integrate.api.nvidia.com/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type":"application/json","User-Agent":"Mozilla/5.0"}, method="POST")
    add_surrogate_to_request(r, "custom.nvidia", allowed_hosts=["integrate.api.nvidia.com"])
    with urllib.request.urlopen(r, timeout=300) as resp:
        return read_json_response(resp)

def upstream(req):
    body = {"model": MODEL, "messages": to_messages(req), "max_tokens": req.get("max_output_tokens") or 4096}
    tools = to_tools(req)
    if tools: body["tools"] = tools
    r = urllib.request.Request("https://integrate.api.nvidia.com/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type":"application/json","User-Agent":"Mozilla/5.0"}, method="POST")
    add_surrogate_to_request(r, "custom.nvidia", allowed_hosts=["integrate.api.nvidia.com"])
    with urllib.request.urlopen(r, timeout=300) as resp:
        return read_json_response(resp)

def response_object(rid, output, status="completed"):
    return {"id":rid,"object":"response","created_at":int(time.time()),"status":status,
            "model":MODEL,"output":output,"parallel_tool_calls":True,
            "tool_choice":"auto","tools":[],"usage":None}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.rstrip("/").endswith("/models"):
            self.send_json({"object":"list","data":[{"id":m,"object":"model"} for m in MODELS]})
        else:
            self.send_json({"status":"ok","model":MODEL})
    def send_json(self, obj, code=200):
        b=json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        tok = gateway_token()
        if tok and self.headers.get("Authorization") != f"Bearer {tok}":
            return self.send_json({"error":{"message":"unauthorized"}}, 401)
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except Exception:
            return self.send_json({"error":{"message":"bad json"}}, 400)
        if self.path.rstrip("/").endswith("/chat/completions"):
            try:
                d = upstream_chat(req)
            except urllib.error.HTTPError as e:
                return self.send_json({"error":{"message":e.read().decode("utf-8","replace")[:500]}}, e.code)
            except Exception as e:
                return self.send_json({"error":{"message":f"{type(e).__name__}: {e}"}}, 502)
            if not req.get("stream"):
                return self.send_json(d)
            msg = (d.get("choices") or [{}])[0].get("message") or {}
            self.send_response(200); self.send_header("Content-Type","text/event-stream")
            self.send_header("Cache-Control","no-cache"); self.end_headers()
            def chunk(delta, finish=None):
                c = {"id":d.get("id") or "chatcmpl-gw","object":"chat.completion.chunk",
                     "created":int(time.time()),"model":d.get("model") or MODEL,
                     "choices":[{"index":0,"delta":delta,"finish_reason":finish}]}
                self.wfile.write(f"data: {json.dumps(c)}\n\n".encode()); self.wfile.flush()
            chunk({"role":"assistant","content":""})
            if msg.get("content"):
                chunk({"content":msg["content"]})
            for i, tc in enumerate(msg.get("tool_calls") or []):
                fn = tc.get("function") or {}
                chunk({"tool_calls":[{"index":i,"id":tc.get("id"),"type":"function",
                       "function":{"name":fn.get("name"),"arguments":fn.get("arguments") or "{}"}}]})
            chunk({}, "tool_calls" if msg.get("tool_calls") else "stop")
            self.wfile.write(b"data: [DONE]\n\n"); self.wfile.flush()
            return
        rid = "resp_" + uuid.uuid4().hex[:24]
        try:
            d = upstream(req)
        except urllib.error.HTTPError as e:
            return self.send_json({"error":{"message":e.read().decode("utf-8","replace")[:500]}}, e.code)
        except Exception as e:
            return self.send_json({"error":{"message":f"{type(e).__name__}: {e}"}}, 502)
        msg = (d.get("choices") or [{}])[0].get("message") or {}
        output = []
        text = msg.get("content") or ""
        if text:
            output.append({"id":"msg_"+uuid.uuid4().hex[:24],"type":"message","role":"assistant",
                           "status":"completed","content":[{"type":"output_text","text":text,"annotations":[]}]})
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function") or {}
            output.append({"id":"fc_"+uuid.uuid4().hex[:24],"type":"function_call",
                           "call_id":tc.get("id"),"name":fn.get("name"),
                           "arguments":fn.get("arguments") or "{}","status":"completed"})
        if not req.get("stream"):
            return self.send_json(response_object(rid, output))
        # Synthesized SSE stream
        self.send_response(200); self.send_header("Content-Type","text/event-stream")
        self.send_header("Cache-Control","no-cache"); self.end_headers()
        def ev(name, obj):
            self.wfile.write(f"event: {name}\ndata: {json.dumps(obj)}\n\n".encode()); self.wfile.flush()
        ev("response.created", {"type":"response.created","response":response_object(rid, [], "in_progress")})
        for i, item in enumerate(output):
            ev("response.output_item.added", {"type":"response.output_item.added","output_index":i,"item":item})
            if item["type"] == "message":
                ev("response.content_part.added", {"type":"response.content_part.added","item_id":item["id"],
                    "output_index":i,"content_index":0,"part":{"type":"output_text","text":"","annotations":[]}})
                ev("response.output_text.delta", {"type":"response.output_text.delta","item_id":item["id"],
                    "output_index":i,"content_index":0,"delta":text})
                ev("response.output_text.done", {"type":"response.output_text.done","item_id":item["id"],
                    "output_index":i,"content_index":0,"text":text})
                ev("response.content_part.done", {"type":"response.content_part.done","item_id":item["id"],
                    "output_index":i,"content_index":0,"part":item["content"][0]})
            else:
                ev("response.function_call_arguments.delta", {"type":"response.function_call_arguments.delta",
                    "item_id":item["id"],"output_index":i,"delta":item["arguments"]})
                ev("response.function_call_arguments.done", {"type":"response.function_call_arguments.done",
                    "item_id":item["id"],"output_index":i,"arguments":item["arguments"]})
            ev("response.output_item.done", {"type":"response.output_item.done","output_index":i,"item":item})
        ev("response.completed", {"type":"response.completed","response":response_object(rid, output)})

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
