#!/usr/bin/env python3
"""Relay egress VM -> tunnel Tailscale -> proxy HP -> internet (IP rumah).

Jalankan di VM:  python3 phone_egress_relay.py serve   # dengar 127.0.0.1:8890
Tes:             python3 phone_egress_relay.py test    # cek IP keluar + x.com
Password proxy HP dibaca dari env PHONE_PROXY_PASSWORD (jangan di file/chat).
Alat lain memakai EGRESS_PROXY=http://127.0.0.1:8890
"""
import os, socket, subprocess, sys, threading, base64

PHONE = (os.environ.get("PHONE_PROXY_HOST","100.74.181.42"), int(os.environ.get("PHONE_PROXY_PORT","8080")))
LISTEN = ("127.0.0.1", 8890)

def tunnel_addr():
    p = os.environ.get("HTTPS_PROXY", "")
    host = p.split("@")[-1].split(":")[0]
    return host, 3130

def connect_via_tunnel(target_host, target_port):
    """CONNECT ke target lewat tunnel Tailscale (port 3130)."""
    th, tp = tunnel_addr()
    s = socket.create_connection((th, tp), timeout=15)
    auth = ""
    p = os.environ.get("HTTPS_PROXY", "")
    if "@" in p:
        cred = p.split("//",1)[1].split("@")[0]
        auth = f"Proxy-Authorization: Basic {base64.b64encode(cred.encode()).decode()}\r\n"
    s.sendall(f"CONNECT {target_host}:{target_port} HTTP/1.1\r\nHost: {target_host}:{target_port}\r\n{auth}\r\n".encode())
    resp = b""
    while b"\r\n\r\n" not in resp:
        chunk = s.recv(4096)
        if not chunk: break
        resp += chunk
    if b" 200" not in resp.split(b"\r\n")[0]:
        raise ConnectionError(f"tunnel CONNECT gagal: {resp[:120]!r}")
    return s

def pipe(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d: break
            b.sendall(d)
    except OSError:
        pass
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
        first = req.split(b"\r\n")[0].decode(errors="replace")
        # Teruskan request apa adanya ke proxy HP lewat tunnel, tambah auth HP
        upstream = connect_via_tunnel(*PHONE)
        pw = os.environ.get("PHONE_PROXY_PASSWORD", "")
        if pw and b"Proxy-Authorization" not in req:
            token = base64.b64encode(f"muse:{pw}".encode()).decode()
            req = req.replace(b"\r\n\r\n", f"\r\nProxy-Authorization: Basic {token}\r\n\r\n".encode(), 1)
        upstream.sendall(req)
        t = threading.Thread(target=pipe, args=(client, upstream), daemon=True)
        t.start(); pipe(upstream, client)
    except Exception as e:
        print(f"relay error: {e}", file=sys.stderr)
        try: client.close()
        except OSError: pass

def serve():
    srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(LISTEN); srv.listen(50)
    print(f"relay jalan di http://{LISTEN[0]}:{LISTEN[1]} -> HP {PHONE[0]}:{PHONE[1]}")
    while True:
        c, _ = srv.accept()
        threading.Thread(target=handle, args=(c,), daemon=True).start()

def test():
    env = dict(os.environ)
    for url in ("https://api.ipify.org", "https://x.com/"):
        r = subprocess.run(["curl","-sS","-m","20","-x",f"http://{LISTEN[0]}:{LISTEN[1]}",
                            "-o","/dev/null","-w","%{http_code}",url],
                           capture_output=True, text=True, env=env)
        print(url, "->", r.stdout.strip() or "000", r.stderr.strip()[:100])

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "test"
    serve() if cmd == "serve" else test()
