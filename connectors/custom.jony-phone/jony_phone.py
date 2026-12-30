#!/usr/bin/env python3
"""Klien connector live Jony <-> HP (Jony Game Controller v5.4).

Tanpa debugging nirkabel, tanpa pairing ADB. Jalur: VM -> tunnel proxy
CONNECT :3130 -> Tailscale HP (100.108.173.4:8765) -> server lokal
ber-token di aplikasi. Token ditampilkan di aplikasi HP; berikan lewat
--token atau env JONY_PHONE_TOKEN. Token tidak disimpan di file ini.

Contoh:
  jony_phone.py --token XXX ping
  jony_phone.py --token XXX status
  jony_phone.py --token XXX screen
  jony_phone.py --token XXX screenshot /tmp/hp.png
  jony_phone.py --token XXX command start:SEMUA
  jony_phone.py --token XXX command tap:50,85
  jony_phone.py --token XXX command stop
  jony_phone.py --token XXX debug                 # indeks protokol
  jony_phone.py --token XXX debug Runtime.evaluateDecision
  jony_phone.py --token XXX debug DOM.querySelector '{"role":"klaim"}'
  jony_phone.py --token XXX debug Input.dispatchTap '{"x":50,"y":65}'
  jony_phone.py --token XXX debug Page.screencastFrame
  jony_phone.py --token XXX debug Target.activateTarget '{"package":"com.fruit.slicerush"}'

Protokol debugging jony-debug/1 (ala CDP): domain Target, Page,
DOM, Runtime, Input, Log (alias Network), Emulation. Endpoint
POST /debug/<Domain>/<method> body JSON datar, token wajib.
Tombol terlarang tidak bisa diketuk; Runtime tidak mengevaluasi
kode arbitrer.
"""
import argparse
import json
import os
import socket
import sys
import urllib.parse

PHONE_HOST = os.environ.get("JONY_PHONE_HOST", "100.108.173.4")
PHONE_PORT = int(os.environ.get("JONY_PHONE_PORT", "8765"))
# Tunnel Tailscale = host proxy runtime (HTTPS_PROXY) dengan port 3130,
# BUKAN 127.0.0.1:3130 (tidak ada yang listen di sana -> connection refused).
_proxy_host = urllib.parse.urlparse(
    os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or ""
).hostname
PROXY = (os.environ.get("JONY_TUNNEL_HOST") or _proxy_host or "127.0.0.1", 3130)


def request(method, path, token, body=b""):
    sock = socket.create_connection(PROXY, timeout=20)
    try:
        connect = (
            f"CONNECT {PHONE_HOST}:{PHONE_PORT} HTTP/1.1\r\n"
            f"Host: {PHONE_HOST}:{PHONE_PORT}\r\n\r\n"
        ).encode()
        sock.sendall(connect)
        resp = b""
        while b"\r\n\r\n" not in resp:
            chunk = sock.recv(4096)
            if not chunk:
                break
            resp += chunk
        if b" 200" not in resp.split(b"\r\n")[0]:
            raise RuntimeError(f"tunnel menolak: {resp[:200]!r}")
        req = (
            f"{method} {path} HTTP/1.1\r\n"
            f"Host: {PHONE_HOST}\r\n"
            f"X-Jony-Token: {token}\r\n"
            f"Content-Length: {len(body)}\r\n"
            "Connection: close\r\n\r\n"
        ).encode() + body
        sock.sendall(req)
        data = b""
        while True:
            chunk = sock.recv(65536)
            if not chunk:
                break
            data += chunk
        head, _, payload = data.partition(b"\r\n\r\n")
        return head.decode(errors="replace"), payload
    finally:
        sock.close()


DEBUG_DOMAINS = ("Target", "Page", "DOM", "Runtime", "Input", "Log",
                 "Network", "Emulation")


def parse_debug_target(target):
    """'Runtime.evaluateDecision' -> ('Runtime', 'evaluateDecision');
    '' -> indeks protokol; selain itu ValueError."""
    target = (target or "").strip()
    if not target:
        return ("", "")
    domain, dot, method = target.partition(".")
    if not dot or not method or domain not in DEBUG_DOMAINS:
        raise ValueError(
            f"target debug harus <Domain>.<method>, domain salah satu "
            f"{', '.join(DEBUG_DOMAINS)}: {target!r}")
    return (domain, method)


def debug_path(domain, method):
    if not domain:
        return "/debug"
    return f"/debug/{domain}/{method}"


def debug_request(token, domain, method, params=None):
    """Satu panggilan protokol debugging; kembalikan dict hasil."""
    body = json.dumps(params or {}).encode()
    head, payload = request("POST", debug_path(domain, method), token, body)
    return json.loads(payload.decode(errors="replace"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--token", default=os.environ.get("JONY_PHONE_TOKEN", ""))
    ap.add_argument("action", choices=["ping", "status", "screen", "screenshot",
                                       "command", "debug", "health",
                                       "apps", "device", "log"])
    ap.add_argument("arg", nargs="?", default="")
    ap.add_argument("arg2", nargs="?", default="")
    args = ap.parse_args()
    if args.action != "ping" and not args.token:
        print("Token wajib: --token <token dari aplikasi HP>", file=sys.stderr)
        return 2
    if args.action == "ping":
        head, payload = request("GET", "/ping", args.token)
    elif args.action == "status":
        head, payload = request("GET", "/status", args.token)
    elif args.action == "screen":
        head, payload = request("GET", "/screen", args.token)
    elif args.action == "screenshot":
        head, payload = request("GET", "/screenshot", args.token)
        out = args.arg or "/tmp/jony-phone.png"
        with open(out, "wb") as f:
            f.write(payload)
        print(f"screenshot {len(payload)} byte -> {out}")
        return 0
    elif args.action in ("health", "apps", "device", "log"):
        head, payload = request("GET", "/" + args.action, args.token)
    elif args.action == "debug":
        try:
            domain, method = parse_debug_target(args.arg)
            params = json.loads(args.arg2) if args.arg2 else {}
            if not isinstance(params, dict):
                raise ValueError("parameter debug harus objek JSON")
        except ValueError as e:
            print(str(e), file=sys.stderr)
            return 2
        print(json.dumps(debug_request(args.token, domain, method, params),
                         ensure_ascii=False, indent=1))
        return 0
    else:
        head, payload = request("POST", "/command", args.token,
                                args.arg.encode())
    print(payload.decode(errors="replace"))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError) as e:
        print(f"Connector HP belum terjangkau: {e}\n"
              "Cek: aplikasi v5.4 terpasang & Aksesibilitas ON, Tailscale HP aktif.",
              file=sys.stderr)
        raise SystemExit(1)
