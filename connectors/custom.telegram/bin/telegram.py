#!/usr/bin/env python3
"""Telegram Bot API helper via custom.telegram connector.
Usage:
  python3 telegram.py getMe
  python3 telegram.py getUpdates [--offset N]
  python3 telegram.py sendMessage --chat-id ID --text "pesan"
Credential never appears in this file; it is a surrogate swapped by authd.

PENTING (bug yang diperbaiki 24 Nov 2026): JANGAN pakai
dynamic_credentials.url_with_surrogate_path_segment di sini. Fungsi itu
menjalankan urllib.parse.quote(surrogate, safe="") sehingga ":" pada
"hsurr:..." jadi "%3A". Sentinel/authd tidak mengenali "hsurr%3A..."
sehingga token asli tidak pernah ditukar masuk — Telegram menerima token
berbentuk "hsurr..." dan menjawab 404 Not Found. Token Telegram asli
sendiri mengandung ":" dan dikirim tanpa encode di path
(/bot123456:ABC.../getMe), jadi surrogate mentah juga harus begitu.
Bukti 24 Nov 22:47 WIB: URL surrogate mentah -> getMe HTTP 200
(@Musepredictbot); URL ter-encode %3A -> HTTP 404.
"""
import sys, json, argparse, urllib.request, urllib.parse
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import dynamic_credential_entry, read_json_response

CRED = "custom.telegram"
HOSTS = ["api.telegram.org"]

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")

def _bot_url(method):
    # Surrogate mentah, TANPA quote: ":" harus tetap ":" agar authd mengenalinya.
    entry = dynamic_credential_entry(CRED)
    surrogate = str(entry["surrogate"]).strip()
    if not surrogate.startswith("hsurr:"):
        raise RuntimeError("surrogate telegram tidak berbentuk hsurr:...")
    return f"https://api.telegram.org/bot{surrogate}/{method}"

def call(method, payload=None):
    url = _bot_url(method)
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method="POST" if data else "GET")
    if data:
        req.add_header("Content-Type", "application/json")
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=30) as resp:
        return read_json_response(resp)

def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("getMe")
    gu = sub.add_parser("getUpdates")
    gu.add_argument("--offset", type=int, default=None)
    sm = sub.add_parser("sendMessage")
    sm.add_argument("--chat-id", required=True)
    sm.add_argument("--text", required=True)
    args = p.parse_args()
    if args.cmd == "getMe":
        print(json.dumps(call("getMe"), indent=2, ensure_ascii=False))
    elif args.cmd == "getUpdates":
        payload = {}
        if args.offset is not None:
            payload["offset"] = args.offset
        print(json.dumps(call("getUpdates", payload), indent=2, ensure_ascii=False))
    elif args.cmd == "sendMessage":
        print(json.dumps(call("sendMessage", {"chat_id": args.chat_id, "text": args.text}), indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
