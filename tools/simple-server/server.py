#!/usr/bin/env python3
"""Server contoh sederhana, hanya pustaka bawaan Python.
Jalan: python3 server.py [port]
Buka:  http://127.0.0.1:8765/  dan  /health
"""
import json, sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            body = {"status": "ok", "time_utc": datetime.now(timezone.utc).isoformat()}
            data = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
        elif self.path == "/":
            data = "<h1>Server jalan</h1><p>Ini server buatan sendiri di VM Linux.</p>".encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
        else:
            data = b"Tidak ditemukan"
            self.send_response(404)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"Server jalan di http://127.0.0.1:{port}/  (Ctrl+C untuk berhenti)", flush=True)
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
