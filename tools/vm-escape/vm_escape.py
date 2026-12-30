#!/usr/bin/env python3
"""vm-escape: diagnosa kenapa sebuah tugas/situs tidak bisa dari VM,
lalu arahkan ke jalur yang TERBUKTI bisa.

Jalur yang ada (berurutan, dari yang termurah):
  1. VM langsung      — curl / browser cloud. Gratis, coba dulu.
  2. QuanticData      — baca (read-only) lewat IP residensial, via MCP
                        Claude Code. Terbukti: x.com/reapwin HTTP 200
                        saat cloud kena 403. Hanya untuk BACA, bukan
                        login/posting. Pakai hanya bila butuh IP
                        residensial (aturan user 11 Des 01:57 WIB).
  3. Browser perangkat — Chrome extension di HP/komputer user.
                        IP rumah terpercaya + sesi login tersimpan
                        (Telegram, Google, X @celbab1111). Satu-satunya
                        jalur untuk: login QR Telegram, Turnstile yang
                        menolak IP datacenter, upload file lewat
                        file picker asli.
  4. Tangkap sesi -> VM — setelah login berhasil di perangkat, tangkap
                        endpoint / session cookie sekali, lalu kerjakan
                        sisanya lewat HTTP dari VM (terbukti polanya di
                        pr.social: API session-cookie, Turnstile hanya
                        saat login).
  5. Langkah manusia  — bila semua jalur otomatis gagal, beri instruksi
                        persis 1 langkah yang hanya user bisa lakukan.
                        Jangan pura-pura bisa.

Yang alat ini TIDAK lakukan (batas jujur):
  - Tidak memecahkan Turnstile/CAPTCHA otomatis, tidak memakai solver
    berbayar (biaya jauh lebih besar dari hadiah tugas, mis. $0,004).
  - Tidak menebak password / kode OTP / seed phrase.
  - Tidak menyimpan kredensial; tidak ada kunci di file ini.

Penggunaan:
  python3 vm_escape.py check <url> [--task read|login|upload|play]
  python3 vm_escape.py route <url> [--task read|login|upload|play]
  python3 vm_escape.py known
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import urllib.request
import urllib.error

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}

# Registry berdasarkan bukti di memori (Des 2026). Bukan tebakan.
KNOWN = {
    "x.com": {
        "block": "403 datacenter IP",
        "evidence": "Cloud kena 403; QuanticData scrape x.com/reapwin HTTP 200, 14.665 karakter (11 Des 02:05 WIB).",
        "read": "quanticdata",
        "login": "device",
        "post": "device",
    },
    "twitter.com": {
        "block": "403 datacenter IP",
        "evidence": "Sama seperti x.com.",
        "read": "quanticdata",
        "login": "device",
        "post": "device",
    },
    "pr.social": {
        "block": "Turnstile menolak IP datacenter",
        "evidence": "Playwright, playwright-stealth, nodriver 0.50.8, Scrapling solve_cloudflare semua gagal 8 Des: token Turnstile tetap 0 setelah 60-65 detik. Blokir IP, bukan fingerprint.",
        "read": "vm",
        "login": "device",
        "upload": "device_then_capture",
    },
    "web.telegram.org": {
        "block": "Tidak ada — profil persisten VM sudah login",
        "evidence": "Login sekali via nomor HP ke profil persisten VM berhasil 11 Des 13:57 WIB, terverifikasi buka ulang 13:59 WIB, dijaga telegram_guard hourly. JANGAN buka sesi Telegram kedua.",
        "read": "vm",
        "login": "vm",
    },
    "telegram.org": {
        "block": "Tidak ada — profil persisten VM sudah login",
        "evidence": "Sama seperti web.telegram.org.",
        "read": "vm",
        "login": "vm",
    },
    "reap.win": {
        "block": "Login Google butuh password di cloud; X 403",
        "evidence": "Login Google tertahan di password 6 Des; SHARE hanya lewat browser perangkat.",
        "read": "vm",
        "login": "device",
    },
    "play.capsgame.tg": {
        "block": "Tidak ada — jalan di cloud 1",
        "evidence": "Run per jam #388 selesai 11 Des 12:52 WIB, saldo 7.768.",
        "read": "vm",
        "login": "vm",
    },
    "suncrown.tapegame.org": {
        "block": "Cloudflare 'Verify you are human' gagal di cloud browser (IP datacenter)",
        "evidence": "12 Des 2026 21:53-22:30 WIB: undangan Hayoloh zfy9s4bf terdeteksi, formulir Log in email terisi login tersimpan, checkbox Cloudflare 'Verification failed' berulang dan tidak pernah 'Success!' di cloud 1; tombol Log in belum ditekan, kredensial belum dinilai. Fetch mentah VM HTTP 200 (baca bisa, login tidak). Egress VM datacenter Fastly berotasi, proxy HP belum hidup, QuanticData proxies_total 0 (cek 22:37 WIB).",
        "read": "vm",
        "login": "device",
        "play": "device_then_capture",
    },
    "ageofshards.com": {
        "block": "Tidak ada — jalan di cloud",
        "evidence": "Farming 24 jam jalan, Lv 15, 11 Des 12:49 WIB.",
        "read": "vm",
        "login": "vm",
    },
}

ROUTES = {
    "vm": "VM langsung (browser cloud / curl) — gratis, coba dulu.",
    "quanticdata": "QuanticData IP residensial via MCP Claude Code — BACA SAJA (scrape). Terbukti untuk X 403. Jangan dipakai untuk pencarian/baca web biasa.",
    "device": "Browser perangkat user (Chrome extension) — IP rumah terpercaya + sesi login tersimpan. Minta user kirim pesan dari perangkat itu / izinkan saat diminta.",
    "device_then_capture": "Login dulu di perangkat, lalu tangkap 1x endpoint/session cookie-nya, setelah itu kerjakan lewat HTTP dari VM.",
    "human": "Langkah manusia — hanya user yang bisa: scan QR, isi password/OTP, selesaikan Turnstile, pilih file di HP.",
}


def host_of(url):
    return urllib.request.urlparse(url).netloc.lower().removeprefix("www.")


def check(url, timeout=15):
    """Tes fetch langsung dari VM. Kembalikan dict hasil."""
    req = urllib.request.Request(url, headers=UA, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(4096).decode("utf-8", "ignore").lower()
            status = r.status
    except urllib.error.HTTPError as e:
        status = e.code
        try:
            body = e.read(4096).decode("utf-8", "ignore").lower()
        except Exception:
            body = ""
    except Exception as e:
        return {"url": url, "vm_status": None, "vm_ok": False,
                "classification": "timeout_or_dns",
                "detail": f"VM tidak bisa mencapai situs: {type(e).__name__}: {e}"}
    if status == 200:
        if "turnstile" in body or "cf-turnstile" in body or "challenges.cloudflare" in body:
            cls, detail = "turnstile", "HTTP 200 tapi halaman memuat Turnstile — login dari VM kemungkinan ditolak IP datacenter."
        elif "qr" in body and "telegram" in body:
            cls, detail = "qr_login", "Halaman login QR terdeteksi."
        else:
            cls, detail = "ok", "VM bisa baca langsung (fetch mentah)."
        out = {"url": url, "vm_status": status, "vm_ok": cls == "ok",
               "classification": cls, "detail": detail}
        # Fetch mentah 200 TIDAK berarti browser/login di VM jalan:
        # X 403 dan Turnstile muncul di browser, bukan di fetch mentah.
        host = host_of(url)
        for domain, info in KNOWN.items():
            if (host == domain or host.endswith("." + domain)) and not info["block"].startswith("Tidak ada"):
                out["known_block_warning"] = f"Raw fetch 200, tapi blokir terdaftar untuk {domain}: {info['block']}. Pakai `route` untuk jalur yang benar."
                out["vm_ok"] = False
                break
        return out
    if status in (401, 403):
        return {"url": url, "vm_status": status, "vm_ok": False,
                "classification": "blocked_403",
                "detail": f"HTTP {status} dari VM — kemungkinan blokir IP datacenter / butuh login."}
    if status == 429:
        return {"url": url, "vm_status": status, "vm_ok": False,
                "classification": "rate_limited",
                "detail": "HTTP 429 — berhenti, jangan retry berulang."}
    return {"url": url, "vm_status": status, "vm_ok": False,
            "classification": f"http_{status}",
            "detail": f"HTTP {status} dari VM."}


def path_readiness(host):
    """v3: status kesiapan tiap jalur sah untuk pr.social/X, dari cek nyata.

    Urutan jalur: residensial -> perangkat -> tangkap sesi -> HTTP VM.
    Tidak ada jalur solver CAPTCHA/Turnstile di sini, selamanya.
    """
    svc = "prsocial" if host.endswith("pr.social") else "x"
    paths = []
    # 1. IP residensial QuanticData
    try:
        import residential_check
        rc = residential_check.check(use_cache=True)
        q = rc["quanticdata"]
        paths.append({
            "path": "residential_quanticdata",
            "ready": bool(rc["residential_ready"]),
            "detail": q["detail"],
            "proxies_total": q.get("proxies_total"),
            "vm_egress_classification": rc["vm_egress"]["classification"],
        })
    except Exception as e:
        paths.append({"path": "residential_quanticdata", "ready": False,
                      "detail": f"cek residensial gagal: {type(e).__name__}"})
    # 2. Browser perangkat (IP rumah + sesi tersimpan di perangkat user)
    paths.append({
        "path": "device_browser",
        "ready": None,
        "detail": "Siap bila perangkat user online dan sesi login ada di sana; "
                  "tidak bisa diverifikasi dari VM.",
    })
    # 3. Tangkap sesi sekali -> profil persisten VM
    try:
        import session_capture
        info = session_capture.summarize_state(svc, session_capture.load_state(svc))
        paths.append({
            "path": "session_capture",
            "ready": bool(info["session_cookie_names"]),
            "detail": ("storage-state ada dengan cookie sesi: "
                       + ", ".join(info["session_cookie_names"])
                       if info["session_cookie_names"] else
                       "Belum ada sesi tertangkap untuk layanan ini "
                       "(storage-state kosong/tidak ada)."),
            "state_exists": info["state_exists"],
        })
        session_ready = bool(info["session_cookie_names"])
    except Exception as e:
        session_ready = False
        paths.append({"path": "session_capture", "ready": False,
                      "detail": f"cek sesi gagal: {type(e).__name__}"})
    # 4. HTTP dari VM memakai sesi tertangkap
    paths.append({
        "path": "vm_http_with_session",
        "ready": session_ready,
        "detail": ("Bisa jalan dari VM dengan cookie sesi tertangkap; "
                   "verifikasi dulu: session_capture.py verify " + svc
                   if session_ready else
                   "Menunggu sesi tertangkap dulu (jalur 1/2/3)."),
    })
    return paths


def route(url, task="read"):
    host = host_of(url)
    known = None
    for domain, info in KNOWN.items():
        if host == domain or host.endswith("." + domain):
            known = info
            break
    result = check(url)
    task_key = task if task in ("read", "login", "upload", "post", "play") else "read"
    if known:
        best = known.get(task_key) or known.get("read") or "vm"
        evidence = known["evidence"]
        block = known["block"]
    else:
        # Situs belum dikenal: putuskan dari hasil tes VM.
        if result["vm_ok"]:
            best, block, evidence = "vm", "Tidak ada blokir terdeteksi", "Tes VM langsung: " + result["detail"]
        elif result["classification"] == "blocked_403":
            best, block, evidence = ("quanticdata" if task_key == "read" else "device"), "403 dari VM", "Tes VM langsung: " + result["detail"]
        elif result["classification"] == "turnstile":
            best, block, evidence = "device", "Turnstile di halaman", "Tes VM langsung: " + result["detail"]
        elif result["classification"] == "qr_login":
            best, block, evidence = "device", "Login QR", "Tes VM langsung: " + result["detail"]
        else:
            best, block, evidence = "device", result["classification"], "Tes VM langsung: " + result["detail"]
    steps = []
    if best == "vm":
        steps = ["1. Kerjakan langsung dari VM (browser cloud / curl)."]
    elif best == "quanticdata":
        steps = [
            "1. Coba VM langsung dulu — bila 403, lanjut langkah 2.",
            "2. Baca lewat QuanticData IP residensial (MCP Claude Code, scrape read-only).",
            "3. Bila butuh login/posting, pindah ke browser perangkat — QuanticData tidak bisa login.",
        ]
    elif best == "device":
        steps = [
            "1. Jangan buang waktu retry di VM — blokirnya IP/sesi, bukan skill browser.",
            "2. Kerjakan lewat browser perangkat user (Chrome extension): IP rumah terpercaya + sesi tersimpan.",
            "3. Bila butuh bukti/angka, minta user kirim screenshot atau hasil dari perangkat itu.",
        ]
    elif best == "device_then_capture":
        steps = [
            "1. Login di browser perangkat (Turnstile lolos di IP rumah).",
            "2. Tangkap sekali endpoint upload / session cookie dari sesi perangkat itu.",
            "3. Setelah itu kerjakan sisanya lewat HTTP dari VM dengan cookie sesi tersebut.",
        ]
    else:
        steps = ["1. Beri user 1 langkah persis yang hanya dia bisa lakukan (scan QR / password / OTP / Turnstile)."]
    out = {
        "url": url, "task": task_key, "host": host,
        "vm_check": result, "known_block": block, "evidence": evidence,
        "recommended_route": best, "route_description": ROUTES[best],
        "steps": steps,
    }
    if host.endswith("pr.social") or host.endswith("x.com") or host.endswith("twitter.com"):
        out["path_readiness_v3"] = path_readiness(host)
        out["path_order_v3"] = ["residential_quanticdata", "device_browser",
                                "session_capture", "vm_http_with_session"]
    return out


def main():
    p = argparse.ArgumentParser(description="vm-escape: diagnosa blokir VM dan arahkan ke jalur yang bisa.")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("check", "route"):
        sp = sub.add_parser(name)
        sp.add_argument("url")
        sp.add_argument("--task", default="read", choices=["read", "login", "upload", "post", "play"])
    sub.add_parser("known")
    args = p.parse_args()
    if args.cmd == "known":
        print(json.dumps(KNOWN, indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "check":
        print(json.dumps(check(args.url), indent=2, ensure_ascii=False))
        return 0
    print(json.dumps(route(args.url, args.task), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
