#!/usr/bin/env python3
"""Local relay 127.0.0.1:8891 -> upstream HTTP proxy with preemptive auth.
Chromium's proxy-auth flow gets ERR_CONNECTION_RESET from the QuanticData
gateway while curl (preemptive Proxy-Authorization) works; this relay adds
the header up front. Upstream from EGRESS_PROXY env, never printed."""
import base64, os, socket, threading, urllib.parse, sys

pu = urllib.parse.urlparse(os.environ["EGRESS_PROXY"])
UP = (pu.hostname, pu.port or 80)
TOKEN = base64.b64encode(
    f"{urllib.parse.unquote(pu.username or '')}:{urllib.parse.unquote(pu.password or '')}".encode()
).decode()
LISTEN = ("127.0.0.1", int(os.environ.get("RELAY_PORT", "8891")))

def pipe(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d: break
            b.sendall(d)
    except OSError: pass
    finally:
        for x in (a, b):
            try: x.shutdown(socket.SHUT_RDWR)
            except OSError: pass

def handle(client):
    try:
        req = b""
        while b"\r\n\r\n" not in req:
            chunk = client.recv(4096)
            if not chunk: return
            req += chunk
        upstream = socket.create_connection(UP, timeout=20)
        if b"Proxy-Authorization" not in req:
            req = req.replace(b"\r\n\r\n",
                f"\r\nProxy-Authorization: Basic {TOKEN}\r\n\r\n".encode(), 1)
        upstream.sendall(req)
        threading.Thread(target=pipe, args=(client, upstream), daemon=True).start()
        pipe(upstream, client)
    except Exception as e:
        print("relay error", str(e)[:160], file=sys.stderr)
        try: client.close()
        except OSError: pass

srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(LISTEN); srv.listen(100)
print(f"auth relay http://{LISTEN[0]}:{LISTEN[1]} -> {UP[0]}:{UP[1]}", flush=True)
while True:
    c, _ = srv.accept()
    threading.Thread(target=handle, args=(c,), daemon=True).start()
