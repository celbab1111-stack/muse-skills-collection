#!/usr/bin/env python3
"""Toolkit egress canggih VM->HP: pindai proxy HP, relay lokal, tes IP/X, pantau.

  scan   : pindai port proxy umum di HP via tunnel Tailscale
  serve  : relay 127.0.0.1:8890 -> proxy HP terdeteksi (auto-pilih port hidup)
  test   : IP keluar + status x.com lewat relay
  watch  : pantau tiap 30 dtk, laporkan saat proxy HP hidup/mati
Password proxy HP: env PHONE_PROXY_PASSWORD (tidak pernah di file/chat).
"""
import os, socket, subprocess, sys, threading, base64, time, json

PHONE_HOST = os.environ.get("PHONE_PROXY_HOST", "100.108.173.4")
CANDIDATE_PORTS = [8080, 8889, 1080, 3128, 8888, 8000]
LISTEN = ("127.0.0.1", 8890)
STATE = os.path.expanduser("~/workspace/tools/datacenter-ip-escape/egress-state.json")

def tunnel_addr():
    p = os.environ.get("HTTPS_PROXY", "")
    return p.split("@")[-1].split(":")[0], 3130

def connect_via_tunnel(host, port, timeout=8):
    th, tp = tunnel_addr()
    s = socket.create_connection((th, tp), timeout=timeout)
    auth = ""
    p = os.environ.get("HTTPS_PROXY", "")
    if "@" in p:
        cred = p.split("//", 1)[1].split("@")[0]
        auth = f"Proxy-Authorization: Basic {base64.b64encode(cred.encode()).decode()}\r\n"
    s.sendall(f"CONNECT {host}:{port} HTTP/1.1\r\nHost: {host}:{port}\r\n{auth}\r\n".encode())
    resp = b""
    s.settimeout(timeout)
    while b"\r\n\r\n" not in resp:
        chunk = s.recv(4096)
        if not chunk: break
        resp += chunk
    if b" 200" not in resp.split(b"\r\n")[0]:
        s.close(); raise ConnectionError(resp[:100])
    return s

def probe(port):
    try:
        s = connect_via_tunnel(PHONE_HOST, port, timeout=6)
        s.close(); return True
    except Exception:
        return False

def scan():
    alive = [p for p in CANDIDATE_PORTS if probe(p)]
    print(f"HP {PHONE_HOST}: port proxy hidup = {alive or 'tidak ada'}")
    return alive

def pick_port():
    env = os.environ.get("PHONE_PROXY_PORT")
    if env and probe(int(env)): return int(env)
    alive = scan()
    return alive[0] if alive else None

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

def make_handler(phone_port):
    def handle(client):
        try:
            req = b""
            while b"\r\n\r\n" not in req:
                chunk = client.recv(4096)
                if not chunk: return
                req += chunk
            upstream = connect_via_tunnel(PHONE_HOST, phone_port, timeout=15)
            pw = os.environ.get("PHONE_PROXY_PASSWORD", "")
            if pw and b"Proxy-Authorization" not in req:
                token = base64.b64encode(f"muse:{pw}".encode()).decode()
                req = req.replace(b"\r\n\r\n", f"\r\nProxy-Authorization: Basic {token}\r\n\r\n".encode(), 1)
            upstream.sendall(req)
            threading.Thread(target=pipe, args=(client, upstream), daemon=True).start()
            pipe(upstream, client)
        except Exception as e:
            print(f"relay error: {e}", file=sys.stderr)
            try: client.close()
            except OSError: pass
    return handle

def serve():
    port = pick_port()
    if not port:
        print("Proxy HP belum hidup di port mana pun. Nyalakan Every Proxy/tinyproxy di HP dulu.")
        return 1
    json.dump({"phone_host": PHONE_HOST, "phone_port": port, "relay": f"http://{LISTEN[0]}:{LISTEN[1]}"},
              open(STATE, "w"))
    srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(LISTEN); srv.listen(50)
    print(f"relay http://{LISTEN[0]}:{LISTEN[1]} -> HP {PHONE_HOST}:{port}")
    handle = make_handler(port)
    while True:
        c, _ = srv.accept()
        threading.Thread(target=handle, args=(c,), daemon=True).start()

def test():
    for url in ("https://api.ipify.org", "https://x.com/"):
        r = subprocess.run(["curl","-sS","-m","20","-x",f"http://{LISTEN[0]}:{LISTEN[1]}",
                            "-w","\n%{http_code}",url], capture_output=True, text=True)
        out = r.stdout.strip().splitlines()
        print(url, "->", out[-1] if out else "000", (out[0][:60] if len(out)>1 else ""), r.stderr.strip()[:80])

def watch():
    last = None
    while True:
        alive = scan()
        state = bool(alive)
        if state != last:
            print(f"[{time.strftime('%H:%M:%S')}] proxy HP {'HIDUP '+str(alive) if state else 'mati'}", flush=True)
            last = state
        time.sleep(30)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "scan"
    sys.exit({"scan": lambda: 0 if scan() else 1, "serve": serve,
              "test": lambda: (test(), 0)[1], "watch": watch}[cmd]())
