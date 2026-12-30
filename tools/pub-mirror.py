#!/usr/bin/env python3
"""Mirror lokal pub.dev untuk VM ini (dengan cache disk).

Kenapa: egress MITM memutus handshake TLS klien tanpa ALPN http/1.1
(Dart/Java), jadi `dart pub`/`flutter` tidak bisa langsung ke pub.dev.
Proxy ini jalan di 127.0.0.1:8899, meneruskan GET ke https://pub.dev
lewat proxy egress env (urllib), menulis ulang archive_url agar
menunjuk ke mirror lokal, dan meng-cache respons di
~/workspace/tools/pub-mirror-cache/ (upstream lambat).
Pakai: PUB_HOSTED_URL=http://127.0.0.1:8899
"""
import http.server, urllib.request, urllib.error, sys, os, hashlib, json, time

UPSTREAM = "https://pub.dev"
LOCAL = "http://127.0.0.1:8899"
# Prefix -> upstream untuk repo Maven/Gradle (klien Java Gradle juga kena
# pemutusan handshake yang sama). Dipakai init script Gradle:
# ~/workspace/tools/gradle-home/init.d/mirrors.gradle
GOOGLE = "https://dl.google.com/dl/android/maven2/"
CENTRAL = "https://repo.maven.apache.org/maven2/"
PLUGINS = "https://plugins.gradle.org/m2/"
# Rantai fallback per prefix: upstream plugins.gradle.org sering timeout
# lewat egress, jadi coba google/central dulu untuk artefak yang ada di sana.
PREFIXES = {
    "/gradle-plugins/": [GOOGLE, CENTRAL, PLUGINS],
    "/maven-central/": [CENTRAL, GOOGLE],
    "/google-maven/": [GOOGLE, CENTRAL],
}
CACHE = os.path.expanduser("~/workspace/tools/pub-mirror-cache")
os.makedirs(CACHE, exist_ok=True)

def cache_paths(path):
    h = hashlib.sha256(path.encode()).hexdigest()
    return os.path.join(CACHE, h + ".body"), os.path.join(CACHE, h + ".json")

class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, fmt, *args):
        sys.stderr.write("pub-mirror %s\n" % (fmt % args))
    def reply(self, status, ctype, body):
        try:
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass
    def do_HEAD(self):
        self.do_GET()
    def do_GET(self):
        bpath, mpath = cache_paths(self.path)
        if os.path.exists(bpath) and os.path.exists(mpath):
            age = time.time() - os.path.getmtime(bpath)
            ttl = 86400 if self.path.startswith("/api/packages/") else 10**9
            if age < ttl:
                meta = json.load(open(mpath))
                return self.reply(meta["status"], meta["ctype"], open(bpath, "rb").read())
        urls = [UPSTREAM + self.path]
        for prefix, upstreams in PREFIXES.items():
            if self.path.startswith(prefix):
                urls = [u + self.path[len(prefix):] for u in upstreams]
                break
        body = ctype = status = None
        last = None
        for url in urls:
            for attempt in range(3):
                if attempt:
                    time.sleep(min(2 ** attempt, 8))
                req = urllib.request.Request(url, headers={
                    "User-Agent": self.headers.get("User-Agent", "pub-mirror"),
                    "Accept": self.headers.get("Accept", "*/*"),
                })
                try:
                    with urllib.request.urlopen(req, timeout=45) as r:
                        body, ctype, status = r.read(), r.headers.get_content_type(), r.status
                    break
                except urllib.error.HTTPError as e:
                    body, ctype, status = e.read(), "application/json", e.code
                    if status not in (403, 429) and status < 500:
                        break
                    last = e
                except Exception as e:
                    last = e
                    body = ctype = status = None
            if status == 200:
                break
            # 404/403/timeout di upstream ini -> coba upstream berikutnya
            if status is not None and status not in (403, 404, 429) and status < 500:
                break
        if status is None:
            return self.reply(502, "text/plain", str(last).encode())
        if status == 200 and b"pub.dev" in body and (ctype == "application/json" or self.path.startswith("/api/")):
            body = body.replace(b"https://pub.dev", LOCAL.encode())
        if status == 200:
            open(bpath, "wb").write(body)
            json.dump({"status": status, "ctype": ctype, "path": self.path}, open(mpath, "w"))
        self.reply(status, ctype, body)

if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("127.0.0.1", 8899), H).serve_forever()
