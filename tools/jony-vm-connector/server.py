#!/usr/bin/env python3
"""Server connector VM (lokal saja, 127.0.0.1:8767).
VM tidak bisa menerima koneksi masuk dari tailnet (tunnel hanya keluar),
jadi server ini untuk mesin perintah + tes lokal. Jalur HP yang nyata:
phone_poller.py mengambil antrean dari aplikasi HP lewat tunnel keluar.
Token wajib di header X-Jony-Token; token tidak pernah dicatat ke log.
"""
import json, os, secrets, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import engine

BASE = os.path.dirname(os.path.abspath(__file__))
TOKEN_FILE = os.path.join(BASE, "token.txt")
LOG_FILE = os.path.join(BASE, "logs", "server.log")
HOST, PORT = "127.0.0.1", 8767


def load_token():
    if os.path.exists(TOKEN_FILE):
        return open(TOKEN_FILE).read().strip()
    tok = secrets.token_urlsafe(24)
    fd = os.open(TOKEN_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.write(fd, (tok + "\n").encode())
    os.close(fd)
    return tok


TOKEN = load_token()


def log(msg):
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    with open(LOG_FILE, "a") as f:
        f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))


class H(BaseHTTPRequestHandler):
    def _send(self, code, obj=None, raw=None, ctype="application/json"):
        body = raw if raw is not None else json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _auth(self):
        return secrets.compare_digest(self.headers.get("X-Jony-Token", ""),
                                      TOKEN)

    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urlparse(self.path)
        if not self._auth():
            log("GET %s DITOLAK token salah" % u.path)
            return self._send(401, {"ok": False, "error": "token salah"})
        if u.path in ("/ping", "/status"):
            log("GET %s" % u.path)
            return self._send(200, engine.execute(u.path[1:], None))
        if u.path == "/result":
            job = parse_qs(u.query).get("job", [""])[0]
            try:
                p = os.path.join(engine.job_dir(job), "result.apk")
            except ValueError:
                return self._send(400, {"ok": False, "error": "job tidak valid"})
            if not os.path.isfile(p):
                return self._send(404, {"ok": False,
                                        "error": "hasil belum ada"})
            log("GET /result job=%s" % job)
            return self._send(200, raw=open(p, "rb").read(),
                              ctype="application/vnd.android.package-archive")
        log("GET %s DITOLAK di luar daftar putih" % u.path)
        return self._send(403, {"ok": False,
                                "error": "di luar daftar putih"})

    def do_POST(self):
        u = urlparse(self.path)
        if not self._auth():
            log("POST %s DITOLAK token salah" % u.path)
            return self._send(401, {"ok": False, "error": "token salah"})
        length = int(self.headers.get("Content-Length") or 0)
        if u.path == "/upload":
            if length <= 0 or length > engine.MAX_APK:
                return self._send(413, {"ok": False,
                                        "error": "ukuran APK tidak wajar "
                                                 "(maks 300 MB)"})
            name = engine.sanitize_name(
                parse_qs(u.query).get("name", ["aplikasi.apk"])[0])
            job = "job-" + secrets.token_hex(6)
            d = engine.job_dir(job)
            os.makedirs(d, exist_ok=True)
            data = self.rfile.read(length)
            with open(os.path.join(d, "input.apk"), "wb") as f:
                f.write(data)
            with open(os.path.join(d, "meta.json"), "w") as f:
                json.dump({"nama_asli": name, "ukuran": len(data),
                           "waktu": int(time.time())}, f)
            log("POST /upload job=%s nama=%s ukuran=%d" % (job, name, len(data)))
            return self._send(200, {"ok": True, "job": job, "nama": name,
                                    "ukuran": len(data)})
        if u.path == "/command":
            try:
                req = json.loads(self.rfile.read(length) or b"{}")
            except Exception:
                return self._send(400, {"ok": False, "error": "JSON rusak"})
            cmd, job = req.get("command", ""), req.get("job", "")
            if cmd not in engine.WHITELIST:
                log("POST /command DITOLAK perintah=%s" % cmd[:40])
                return self._send(403, {"ok": False,
                                        "error": "perintah tidak ada di "
                                                 "daftar putih",
                                        "perintah_diizinkan":
                                            list(engine.WHITELIST)})
            log("POST /command perintah=%s job=%s" % (cmd, job))
            return self._send(200, engine.execute(cmd, job))
        log("POST %s DITOLAK di luar daftar putih" % u.path)
        return self._send(403, {"ok": False, "error": "di luar daftar putih"})


if __name__ == "__main__":
    os.makedirs(engine.JOBS, exist_ok=True)
    log("server mulai %s:%d" % (HOST, PORT))
    ThreadingHTTPServer((HOST, PORT), H).serve_forever()
