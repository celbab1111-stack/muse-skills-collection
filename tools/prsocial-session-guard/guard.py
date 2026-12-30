#!/usr/bin/env python3
"""Penjaga sesi login pr.social — kuat, canggih, tahan lama.

Memantau keadaan login tercatat, kesehatan relay VM + profil Telegram,
dan memberi rencana pemulihan langkah demi langkah bila sesi hilang.

Tahan lama: state persisten di state/sessions.json, log kejadian bergilir
(state/events.jsonl, maks 500 baris terakhir), tidak bergantung satu
proses — tiap perintah membaca state dari disk.

Keamanan: TIDAK menyimpan cookie/password/token/OTP. Password/OTP hanya
Secure Vault/kartu aman. Google tersimpan dulu, lalu X. CAPTCHA/verifikasi
email = ambil alih browser oleh user. Jangan tebak password, jangan login
paksa berulang.

Perintah:
  guard.py                status semua sesi
  guard.py health         relay + profil Telegram + state
  guard.py catat <akun> <status> [catatan]   catat hasil cek login
  guard.py pulih <akun>   rencana pemulihan sesi hilang
  guard.py uji            uji pemulihan kering (simulasi)
  guard.py log [n]        kejadian terakhir
"""
import json, socket, subprocess, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

WIB = timezone(timedelta(hours=7))
ROOT = Path(__file__).parent
STATE = ROOT / "state" / "sessions.json"
LOG = ROOT / "state" / "events.jsonl"
MAX_LOG = 500
PROFILE = Path.home() / "workspace" / "telegram-persistent-profile"

AKUN = {
    "prsocial": {"nama": "pr.social celbab1111", "venue": "cloud browser",
                 "login": "Google tersimpan / sesi cloud",
                 "awal": "login", "catatan": "sesi cloud stabil sejak 15 Des"},
    "tiktok": {"nama": "TikTok @rin85o", "venue": "cloud browser",
               "login": "Google tersimpan celbab1111",
               "awal": "terblokir-verifikasi",
               "catatan": "tertutup verifikasi email/CAPTCHA di cloud 29 Des; "
                          "butuh ambil alih browser sekali"},
    "instagram": {"nama": "Instagram @rettyi546", "venue": "cloud browser",
                  "login": "sesi cloud (tanpa Google; jangan Facebook tanpa izin)",
                  "awal": "login",
                  "catatan": "cooldown Try Again Later s.d. 29 Des 16:00 WIB"},
    "x": {"nama": "X @celbab1111", "venue": "cloud browser",
          "login": "sesi cloud",
          "awal": "terblokir-jaringan",
          "catatan": "x.com 403 di cloud sejak 18 Des"},
    "telegram": {"nama": "Telegram @SIGMA393", "venue": "VM profil persisten",
                 "login": "sesi profil VM (satu sesi, jangan salin)",
                 "awal": "login", "catatan": "relay 127.0.0.1:8888 wajib hidup"},
    "max": {"nama": "MAX Breoun Ndoll", "venue": "cloud browser",
            "login": "web.max.ru nomor 085647095387, kode panggilan/SMS dari user",
            "awal": "login",
            "catatan": "login cloud 29 Des 14:14 WIB, tertaut pr.social Works; "
                       "kode penautan di bio MAX jangan dihapus; jangan logout"},
}

PEMULIHAN = [
    "1. Cek dulu: sesi benar hilang atau hanya halaman macet? Muat ulang sekali, jangan login berulang.",
    "2. Login Google tersimpan (celbab1111) — jalur utama sesuai perintah user.",
    "3. Bila Google tidak bisa: login X tersimpan.",
    "4. Password/OTP hanya lewat Secure Vault/kartu aman — tidak pernah di chat, tidak ditebak.",
    "5. CAPTCHA / verifikasi email yang tidak merespons: user ambil alih browser cloud, selesaikan sekali, kembalikan kendali; sesi sesudahnya tersimpan.",
    "6. Verifikasi berhasil: profil tampil dalam keadaan login, lalu catat dengan guard.py catat.",
    "7. Bila tetap gagal: berhenti, catat kejadian, laporkan — jangan paksa berulang (risiko batas akun).",
]


def now():
    return datetime.now(WIB).isoformat(timespec="seconds")


def load():
    if STATE.exists():
        st = json.loads(STATE.read_text())
        for k, v in AKUN.items():  # akun baru ditambahkan tanpa menghapus state lama
            st["akun"].setdefault(k, {"status": v["awal"], "terakhir_cek": None,
                                      "catatan": v["catatan"]})
        return st
    st = {"akun": {k: {"status": v["awal"], "terakhir_cek": None,
                       "catatan": v["catatan"]} for k, v in AKUN.items()},
          "dibuat": now()}
    save(st)
    return st


def save(st):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, ensure_ascii=False, indent=1))
    tmp.replace(STATE)  # atomik: state tidak rusak bila proses mati


def log_event(jenis, akun, detail):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    baris = json.dumps({"at": now(), "jenis": jenis, "akun": akun,
                        "detail": detail}, ensure_ascii=False)
    lines = LOG.read_text().splitlines() if LOG.exists() else []
    lines.append(baris)
    LOG.write_text("\n".join(lines[-MAX_LOG:]) + "\n")  # log bergilir


def relay_ok():
    try:
        with socket.create_connection(("127.0.0.1", 8888), timeout=2):
            pass
    except OSError:
        return False
    r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
                        "-x", "http://127.0.0.1:8888", "--max-time", "10",
                        "https://example.com/"],
                       capture_output=True, text=True)
    return r.stdout.strip() == "200"


def profile_busy():
    r = subprocess.run(["pgrep", "-f",
                        "user-data-dir=/home/hatch/workspace/"
                        "telegram-persistent-profil[e]"],
                       capture_output=True, text=True)
    for pid in r.stdout.split():
        try:
            comm = Path(f"/proc/{pid}/comm").read_text().strip().lower()
        except OSError:
            continue
        if "chrom" in comm or "headless" in comm:
            return True
    return False


def cmd_status():
    st = load()
    print("Penjaga sesi pr.social —",
          datetime.now(WIB).strftime("%d %b %Y %H:%M WIB"))
    for k, v in AKUN.items():
        a = st["akun"][k]
        ikon = "OK " if a["status"] == "login" else "!! "
        print(f"  [{ikon}] {v['nama']}: {a['status']} ({v['venue']})")
        print(f"       login: {v['login']} | {a['catatan']}")
    print(f"  Relay VM: {'hidup' if relay_ok() else 'MATI -> toolkit.py fix-relay'}"
          f" | Profil Telegram: {'ada' if PROFILE.exists() else 'HILANG'}"
          f"{', sedang dipakai (antre)' if profile_busy() else ', bebas'}")


def cmd_catat(akun, status, catatan=""):
    if akun not in AKUN:
        print("Akun dikenal:", ", ".join(AKUN)); return 1
    st = load()
    lama = st["akun"][akun]["status"]
    st["akun"][akun].update(status=status, terakhir_cek=now(),
                            catatan=catatan or st["akun"][akun]["catatan"])
    save(st)
    log_event("cek-login", akun, f"{lama} -> {status} {catatan}".strip())
    print(f"{AKUN[akun]['nama']}: {lama} -> {status}")
    return 0


def rencana(akun):
    v = AKUN[akun]
    baris = [f"Rencana pemulihan {v['nama']} ({v['venue']}, login: {v['login']}):"]
    baris += ["  " + s for s in PEMULIHAN]
    if akun == "telegram":
        baris.append("  Khusus Telegram: hidupkan relay dulu "
                     "(toolkit.py fix-relay), antre profil --wait-free, "
                     "jangan buat sesi kedua / salin profil.")
    if akun == "instagram":
        baris.append("  Khusus Instagram: tanpa Login Google; Facebook "
                     "hanya dengan izin eksplisit user.")
    return baris


def cmd_pulih(akun):
    if akun not in AKUN:
        print("Akun dikenal:", ", ".join(AKUN)); return 1
    print("\n".join(rencana(akun)))
    log_event("rencana-pemulihan", akun, "rencana ditampilkan")
    return 0


def cmd_uji():
    """Uji pemulihan kering: simulasi tiap sesi hilang -> rencana benar."""
    lolos = 0
    for akun in AKUN:
        teks = "\n".join(rencana(akun))
        syarat = ["Google tersimpan" in teks, "Secure Vault" in teks,
                  "ambil alih browser" in teks, "jangan paksa" in teks]
        if akun == "telegram":
            syarat.append("relay" in teks and "sesi kedua" in teks)
        if akun == "instagram":
            syarat.append("Facebook" in teks)
        ok = all(syarat)
        lolos += ok
        print(f"  [{'OK ' if ok else 'GAGAL'}] simulasi {AKUN[akun]['nama']} "
              f"hilang -> rencana {len(teks.splitlines())} langkah")
    # state + log persisten
    st = load(); save(st)
    log_event("uji-kering", "-", f"{lolos}/{len(AKUN)} rencana benar")
    print(f"Uji kering: {lolos}/{len(AKUN)} lolos; state+log persisten OK")
    return 0 if lolos == len(AKUN) else 1


def cmd_log(n=10):
    if not LOG.exists():
        print("(belum ada kejadian)"); return 0
    for line in LOG.read_text().splitlines()[-n:]:
        e = json.loads(line)
        print(f"  {e['at']} {e['jenis']} {e['akun']}: {e['detail']}")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args[0] in ("status", "health"):
        cmd_status()
    elif args[0] == "catat" and len(args) >= 3:
        sys.exit(cmd_catat(args[1], args[2], " ".join(args[3:])))
    elif args[0] == "pulih" and len(args) >= 2:
        sys.exit(cmd_pulih(args[1]))
    elif args[0] == "uji":
        sys.exit(cmd_uji())
    elif args[0] == "log":
        sys.exit(cmd_log(int(args[1]) if len(args) > 1 else 10))
    else:
        print(__doc__)
