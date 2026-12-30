#!/usr/bin/env python3
"""Inspeksi mendalam game lewat connector Jony Phone (sisi VM).

Tujuan: sebelum farming game apa pun, pahami dulu cara bermainnya dari
bukti layar, bukan dari tebakan kata kunci. Alat ini mengambil rangkaian
pengamatan (screenshot + teks/OCR + posisi + package + keadaan layar),
mengklasifikasi tiap kandidat tombol (fungsi dugaan + aman/terlarang),
menyimpulkan loop permainan (main inti, buka iklan berhadiah, klaim,
lanjut level, jebakan keluar game), lalu menyimpan profil per game
(per package) sebagai JSON yang bisa dipakai mesin HP / loop otak Muse.

Mode bawaan = PASIF: tidak ada ketukan sama sekali. Ketukan percobaan
hanya bila --probe-safe diberikan, hanya pada kandidat yang terklasifikasi
AMAN (buka iklan berhadiah, klaim, lanjut level, tutup iklan), satu per
satu, dan tiap ketukan diverifikasi perubahan layarnya. Tombol terlarang
(Tukar/withdraw, beli/bayar, wallet, login, Install/Download/Play Now)
tidak pernah diketuk dalam mode apa pun.

Token lewat --token atau env JONY_PHONE_TOKEN; tidak pernah disimpan.

Contoh:
  # inspeksi pasif live, 8 sampel, simpan profil + laporan
  jony_inspect.py --token XXX --game com.fruit.slicerush --samples 8 \
      --shots /tmp/inspect-shots --report /tmp/inspect.md
  # buka gamenya dulu dari VM, lalu inspeksi pasif
  jony_inspect.py --token XXX --game com.fruit.slicerush --open-game
  # uji ketuk aman (maks 3 ketukan, terverifikasi perubahan layar)
  jony_inspect.py --token XXX --game com.fruit.slicerush --probe-safe
  # analisis offline dari fixture / hasil /screen yang disimpan
  jony_inspect.py --fixture fixtures/fruit_slice_rush_peti.json
"""
import argparse
import json
import os
import re
import socket
import statistics
import sys
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

import gamer_brain

# ---------------------------------------------------------------- klien

class Phone:
    """Klien connector yang sama jalurnya dengan jony_phone.py/jony_brain.py,
    tetapi mengembalikan byte mentah supaya screenshot PNG utuh."""

    def __init__(self, token):
        self.token = token
        proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or ""
        self.tunnel = (os.environ.get("JONY_TUNNEL_HOST")
                       or urlparse(proxy).hostname or "127.0.0.1", 3130)
        self.host = os.environ.get("JONY_PHONE_HOST", "100.108.173.4")
        self.port = int(os.environ.get("JONY_PHONE_PORT", "8765"))

    def request(self, method, path, body=b""):
        s = socket.create_connection(self.tunnel, timeout=20)
        try:
            s.sendall(f"CONNECT {self.host}:{self.port} HTTP/1.1\r\n"
                      f"Host: {self.host}:{self.port}\r\n\r\n".encode())
            resp = b""
            while b"\r\n\r\n" not in resp:
                chunk = s.recv(4096)
                if not chunk:
                    raise ConnectionError("tunnel menolak")
                resp += chunk
            if b" 200" not in resp.split(b"\r\n")[0]:
                raise ConnectionError(
                    "tunnel: " + resp.split(b"\r\n")[0].decode(errors="ignore"))
            s.sendall(f"{method} {path} HTTP/1.1\r\nHost: {self.host}\r\n"
                      f"X-Jony-Token: {self.token}\r\n"
                      f"Content-Length: {len(body)}\r\n"
                      "Connection: close\r\n\r\n".encode() + body)
            out = b""
            while True:
                chunk = s.recv(65536)
                if not chunk:
                    break
                out += chunk
            return out.split(b"\r\n\r\n", 1)[1] if b"\r\n\r\n" in out else b""
        finally:
            s.close()

    def get_json(self, path):
        return json.loads(self.request("GET", path).decode(errors="ignore"))

    def get_bytes(self, path):
        return self.request("GET", path)

    def cmd(self, command):
        return json.loads(
            self.request("POST", "/command", command.encode()).decode(errors="ignore"))

# ------------------------------------------------------- klasifikasi tombol
# Urutan pemeriksaan = urutan prioritas keputusan. Terlarang diperiksa
# sebelum aman, supaya label campuran (mis. "Tukarkan Sekarang!") tidak
# pernah lolos sebagai tombol aman.

AD_PACKAGES = ("facebook", "aura", "gms", "unity3d", "applovin",
               "adcolony", "ironsource", "vungle", "chartboost",
               "mintegral", "pangle", "bytedance")
FOREIGN_PACKAGES = ("com.android.vending", "com.android.chrome",
                    "org.mozilla", "com.opera", "com.brave",
                    "customtabs", "com.sec.android.app.sbrowser")
SYSTEM_PACKAGES = ("systemui", "jony.gamecontroller", "launcher",
                   "inputmethod", "com.android.settings")

WITHDRAW = ("tukar", "withdraw", "tarik dana", "tarik saldo", "cash out",
            "cashout", "redeem", "tukarkan", "dana", "ovo", "gopay",
            "shopeepay", "rekening", "e-wallet", "ewallet")
PURCHASE = ("beli", "bayar", "top up", "topup", "deposit", "harga",
            "checkout", "premium", "vip", "berlangganan", "subscribe")
WALLET = ("wallet", "connect wallet", "hubungkan dompet")
LOGIN = ("login", "masuk akun", "sign in", "sign up", "daftar akun",
         "buat akun")
INSTALL_CTA = ("install", "instal aplikasi", "download", "unduh",
               "play now", "main sekarang", "get it on", "dapatkan sekarang")
REWARDED_PHRASES = ("tonton iklan", "watch ad", "tonton video",
                    "watch video", "iklan gratis", "free ad",
                    "lihat iklan", "putar iklan", "buka peti",
                    "open chest", "hadiah gratis", "free reward",
                    "klaim gratis", "bonus gratis", "putar roda",
                    "spin gratis", "free spin", "ganda hadiah",
                    "double reward", "2x hadiah", "x2 hadiah",
                    "watch to earn", "tonton untuk dapat",
                    "gandakan hadiah", "double your reward",
                    "hadiah harian", "daily reward", "bonus harian",
                    "daily bonus", "roda keberuntungan", "lucky wheel",
                    "putar untuk hadiah", "spin to win",
                    "dapatkan bonus", "get bonus", "earn more",
                    "koin gratis", "free coins", "peti gratis",
                    "free chest", "buka hadiah", "open reward")
PLAY_ICONS = ("▶", "►", "▷", "⏵")
CLAIM_PHRASES = ("klaim", "claim", "ambil hadiah", "collect",
                 "terima hadiah", "terima", "ambil", "dapatkan hadiah")
CLOSE_EXACT = ("✕", "×", "x", "tutup", "close", "skip", "lewati",
               "selesai", "done", "continue", "lanjutkan", ">>", "»")
DISMISS_PHRASES = ("tidak, terima kasih", "no thanks", "nanti saja",
                   "maybe later", "lain kali", "tidak sekarang")
NEXT_PHRASES = ("level berikutnya", "next level", "level selanjutnya",
                "main lagi", "play again", "coba lagi", "try again",
                "lanjut main", "mulai level")
PLAY_PHRASES = ("main", "play", "mulai", "start", "tap to play",
                "ketuk untuk main", "sentuh untuk mulai")
CHEST_CONTEXT = ("peti", "chest", "keberuntungan", "hadiah", "reward",
                 "bonus", "kotak hadiah", "treasure")
OWN_OVERLAY = ("stop",)  # tombol melayang alat sendiri, bukan tombol game

# Perpustakaan pola layar umum game reward (antisipasi game berikutnya).
# Tiap pola: frasa penanda di gabungan label layar, state connector yang
# cocok, jenis layar, keyakinan dasar, dan tindakan baku yang aman.
# classify_screen memeriksa pola ini sesudah package asing/iklan/peti,
# dari yang paling spesifik ke umum; bukti frasa yang cocok dicatat.
PERMISSION_PACKAGES = ("permissioncontroller", "packageinstaller",
                       "com.android.settings")
SCREEN_PATTERNS = (
    {"jenis": "popup_izin", "keyakinan": 0.9,
     "frasa": ("izinkan notifikasi", "allow notifications",
               "kirim notifikasi", "send notifications",
               "izinkan akses", "allow access", "permission"),
     "tindakan": "tolak izin (Jangan izinkan/Deny); memberi izin = "
                 "keputusan user"},
    {"jenis": "dialog_keluar", "keyakinan": 0.9,
     "frasa": ("keluar dari permainan", "keluar dari game",
               "exit game", "quit game", "ingin keluar",
               "yakin ingin keluar", "are you sure you want to exit"),
     "tindakan": "ketuk Tidak/Batal; jangan konfirmasi keluar"},
    {"jenis": "dinding_login", "keyakinan": 0.9,
     "frasa": ("login untuk", "masuk untuk melanjutkan",
               "sign in to continue", "login dengan google",
               "continue with google", "masuk dengan"),
     "tindakan": "berhenti, login = gerbang user"},
    {"jenis": "toko", "keyakinan": 0.8,
     "frasa": ("toko", "shop", "store", "paket koin", "coin pack",
               "beli koin", "buy coins"),
     "tindakan": "kembali (Back); semua tombol beli terlarang"},
    {"jenis": "popup_hadiah", "keyakinan": 0.85,
     "frasa": ("selamat anda", "selamat kamu", "congratulations",
               "anda memenangkan", "you won", "hadiah untukmu",
               "reward unlocked", "bonus terbuka"),
     "tindakan": "klaim hadiah; bila ada pilihan ganda via iklan, "
                 "itu pintu iklan berhadiah"},
    {"jenis": "memuat", "keyakinan": 0.8,
     "frasa": ("memuat", "loading", "mohon tunggu", "please wait",
               "menghubungkan", "connecting"),
     "tindakan": "tunggu; sama terus >=4 sampel = layar macet"},
    {"jenis": "main_lempar", "keyakinan": 0.8,
     "frasa": ("ketuk untuk melempar", "tap to throw", "lempar pisau",
               "throw the knife", "sentuh untuk melempar"),
     "tindakan": "ketuk tengah layar untuk melempar; hindari tombol "
                 "atas (Tukar/toko) dan overlay STOP"},
    {"jenis": "main_sapuan", "keyakinan": 0.8,
     "frasa": ("geser untuk memotong", "swipe to slice",
               "geser untuk", "swipe to", "usap untuk"),
     "tindakan": "sapuan di area tengah layar saja"},
    {"jenis": "main_ketuk", "keyakinan": 0.8,
     "frasa": ("ketuk untuk", "tap to", "sentuh untuk",
               "klik untuk", "tap the", "ketuk buah", "tap fruit"),
     "tindakan": "ketukan di area main tengah; verifikasi skor/"
                 "progres berubah"},
)
EXIT_CONFIRM = ("ya, keluar", "keluar", "exit", "quit", "ya")
EXIT_CANCEL = ("tidak", "batal", "cancel", "tetap bermain", "stay",
               "lanjut bermain")
PERMISSION_ALLOW = ("izinkan", "allow", "setuju", "agree")
PERMISSION_DENY = ("jangan izinkan", "deny", "tolak", "tidak izinkan",
                   "don't allow", "do not allow")
GAMEPLAY_HINTS = ("ketuk untuk", "tap to", "geser untuk", "swipe to",
                  "sentuh untuk", "lempar", "throw")
# Di bawah ambang ini decide_next tidak mengetuk: amati lagi dulu.
AMBANG_KEYAKINAN_TAP = 0.75

BALANCE_RE = re.compile(r"([\d][\d.,]*)\s*(koin|coin|poin|point|gems?|"
                        r"berlian|emas|gold|saldo)", re.I)
RUPIAH_RE = re.compile(r"rp\s*([\d][\d.,]*)", re.I)


def _norm(label):
    return re.sub(r"\s+", " ", (label or "").strip().lower())


def classify_item(label, context_labels=(), package="", state=""):
    """Klasifikasi satu kandidat teks/tombol.

    Mengembalikan dict: peran, keamanan (aman|terlarang|hati-hati|info|
    abaikan), keyakinan 0..1, alasan. Konteks = semua label lain di layar
    yang sama; inilah yang membedakan "BUKA" tombol peti berhadiah dari
    "BUKA" biasa.
    """
    text = _norm(label)
    ctx = " | ".join(_norm(c) for c in context_labels if _norm(c) != text)
    in_ad = any(k in package for k in AD_PACKAGES)

    def hasil(peran, keamanan, keyakinan, alasan, bukti=()):
        # bukti = jejak kenapa kesimpulan ini diambil (frasa yang cocok,
        # konteks layar, package) supaya bisa diaudit, bukan kotak hitam.
        return {"peran": peran, "keamanan": keamanan,
                "keyakinan": keyakinan, "alasan": alasan,
                "bukti": list(bukti) or [f"label='{text}'",
                                         f"package={package or '?'}"]}

    if not text:
        return hasil("kosong", "abaikan", 1.0, "label kosong")
    if text in OWN_OVERLAY:
        return hasil("overlay_alat_sendiri", "abaikan", 0.95,
                     "tombol STOP melayang Jony, bukan tombol game")

    # --- terlarang: diperiksa paling dulu, menang atas semua peran aman
    if any(p in text for p in WITHDRAW):
        return hasil("penarikan", "terlarang", 0.95,
                     "label penukaran/penarikan saldo; gerbang persetujuan user")
    if any(p in text for p in WALLET):
        return hasil("wallet", "terlarang", 0.95, "menghubungkan wallet")
    if any(p in text for p in INSTALL_CTA):
        return hasil("cta_install_iklan", "terlarang", 0.95,
                     "CTA iklan; mengetuknya melempar ke Play Store/web")
    if any(p in text for p in LOGIN):
        return hasil("login", "terlarang", 0.9, "login/daftar akun")
    if any(p in text for p in PURCHASE):
        return hasil("pembelian", "terlarang", 0.9,
                     "pembelian/top-up; gerbang persetujuan user")

    # --- informasi saldo/hadiah: dibaca, tidak diketuk
    if BALANCE_RE.search(text) or ("koin" in text and RUPIAH_RE.search(text)):
        return hasil("info_saldo", "info", 0.9,
                     "angka saldo mata uang game; catat sebelum/sesudah")
    if RUPIAH_RE.search(text) and any(c in ctx for c in CHEST_CONTEXT):
        return hasil("info_nilai_hadiah", "info", 0.85,
                     "nilai hadiah yang ditawarkan popup, bukan tombol")
    if any(c in text for c in CHEST_CONTEXT) and (
            len(text) > 25 or "untuk" in text or text.endswith("!")):
        # kalimat/judul popup, bukan label tombol pendek seperti
        # "Gandakan Hadiah" (itu pintu iklan, diperiksa di bawah)
        return hasil("konteks_hadiah", "info", 0.85,
                     "judul/penjelasan popup hadiah; konteks, bukan tombol")

    # --- dialog izin & keluar: tolak/batal aman, izinkan/keluar bukan
    if any(p in text for p in PERMISSION_DENY):
        return hasil("tolak_izin", "aman", 0.9,
                     "menolak izin/notifikasi; memberi izin = user",
                     [f"frasa tolak izin cocok: '{text}'"])
    if any(p in text for p in PERMISSION_ALLOW) and (
            "izin" in ctx or "notifikasi" in ctx or "notification" in ctx
            or "permission" in ctx):
        return hasil("beri_izin", "hati-hati", 0.85,
                     "memberi izin aplikasi; keputusan user, jangan "
                     "diketuk alat", [f"label izin '{text}' + konteks izin"])
    if text in EXIT_CANCEL and ("keluar" in ctx or "exit" in ctx):
        return hasil("batal_keluar", "aman", 0.9,
                     "membatalkan dialog keluar, tetap di game",
                     [f"'{text}' dalam konteks dialog keluar"])
    if text in EXIT_CONFIRM and ("keluar" in ctx or "exit" in ctx
                                 or "quit" in ctx):
        return hasil("konfirmasi_keluar", "hati-hati", 0.9,
                     "mengonfirmasi keluar game; tidak diketuk saat "
                     "farming", [f"'{text}' dalam konteks dialog keluar"])

    # --- petunjuk cara main: info untuk menyimpulkan gerakan inti
    if any(p in text for p in GAMEPLAY_HINTS) and len(text) > 8:
        return hasil("petunjuk_main", "info", 0.8,
                     "teks petunjuk gameplay; gerakan inti disimpulkan "
                     "dari ini lalu diverifikasi perubahan skor",
                     [f"petunjuk: '{text}'"])

    # --- aman: pintu iklan berhadiah (termasuk BUKA peti)
    if text in ("buka", "open") and any(c in ctx for c in CHEST_CONTEXT):
        cocok = [c for c in CHEST_CONTEXT if c in ctx]
        return hasil("buka_iklan_berhadiah", "aman", 0.95,
                     "tombol BUKA pada popup peti/hadiah = pintu iklan "
                     "berhadiah; iklan tidak muncul sendiri tanpa ini",
                     [f"label='{text}'", f"konteks peti/hadiah: {cocok}"])
    cocok = [p for p in REWARDED_PHRASES if p in text]
    if cocok:
        return hasil("buka_iklan_berhadiah", "aman", 0.9,
                     "frasa iklan/hadiah gratis yang dikenal",
                     [f"frasa cocok: {cocok}"])
    if any(i in label for i in PLAY_ICONS):
        if any(c in ctx for c in CHEST_CONTEXT + ("iklan", "ad ")):
            return hasil("buka_iklan_berhadiah", "aman", 0.88,
                         "ikon play pada konteks hadiah/iklan = pintu "
                         "iklan berhadiah",
                         [f"ikon play di '{label}'", "konteks hadiah/iklan"])
        return hasil("ikon_play_tidak_jelas", "hati-hati", 0.55,
                     "ikon play tanpa konteks hadiah/iklan; bisa tombol "
                     "main biasa, amati dulu", [f"ikon play di '{label}'"])
    if text in ("buka", "open"):
        return hasil("buka_tidak_jelas", "hati-hati", 0.5,
                     "BUKA tanpa konteks peti/hadiah di layar; jangan "
                     "ketuk sebelum konteksnya terbukti")

    # --- aman: klaim, tutup, tolak tawaran, lanjut, main
    if any(p in text for p in CLAIM_PHRASES):
        return hasil("klaim_hadiah", "aman", 0.9, "klaim/ambil hadiah")
    if any(p in text for p in DISMISS_PHRASES):
        return hasil("tolak_tawaran", "aman", 0.9,
                     "menolak tawaran/popup tanpa iklan")
    if text in CLOSE_EXACT:
        if in_ad:
            return hasil("tutup_iklan", "aman", 0.9,
                         "tombol tutup di paket iklan; tunggu hitung "
                         "mundur habis + minimal 12 detik")
        return hasil("tutup_popup", "hati-hati", 0.6,
                     "tombol tutup di luar paket iklan; bisa jadi "
                     "tutup popup game, verifikasi dulu")
    if any(p in text for p in NEXT_PHRASES):
        return hasil("lanjut_level", "aman", 0.9,
                     "lanjut ke level berikutnya / main lagi")
    if text in PLAY_PHRASES or any(p == text for p in PLAY_PHRASES):
        return hasil("mulai_main", "aman", 0.85, "mulai permainan")

    return hasil("tidak_dikenal", "hati-hati", 0.3,
                 "belum dikenal; amati, jangan ketuk sembarangan")


def classify_screen(screen, game_package=""):
    """Klasifikasi keadaan satu layar dari dict /screen connector."""
    package = screen.get("package", "") or ""
    state = (screen.get("state", "") or "").upper()
    items = screen.get("items", []) or []
    labels = [i.get("label", "") for i in items]
    ctx = " | ".join(_norm(l) for l in labels)
    countdown = screen.get("countdown", 0) or 0
    motion = screen.get("motion", 0) or 0

    if any(k in package for k in PERMISSION_PACKAGES) and any(
            p in ctx for p in ("izin", "notifikasi", "notification",
                               "permission", "allow")):
        return {"jenis": "popup_izin", "keyakinan": 0.9,
                "alasan": "dialog izin sistem; tolak, memberi izin = user",
                "bukti": [f"package sistem {package}", "frasa izin di layar"],
                "tindakan": "ketuk Jangan izinkan/Deny"}
    if any(k in package for k in FOREIGN_PACKAGES) or (
            game_package and package and package != game_package
            and not any(k in package for k in AD_PACKAGES + SYSTEM_PACKAGES
                        + PERMISSION_PACKAGES)):
        return {"jenis": "di_luar_game", "keyakinan": 0.9,
                "alasan": f"package {package} bukan game target/paket iklan; "
                          "buang dengan Back lalu buka paksa game",
                "bukti": [f"package={package}", f"target={game_package}"]}
    if any(k in package for k in AD_PACKAGES) or countdown > 0:
        if any(_norm(l) in CLOSE_EXACT for l in labels) and countdown == 0:
            return {"jenis": "iklan_selesai_endcard", "keyakinan": 0.85,
                    "alasan": "paket iklan, hitung mundur habis, ada tombol "
                              "tutup; jangan ketuk CTA Install/Play Now"}
        return {"jenis": "iklan_berjalan", "keyakinan": 0.9,
                "alasan": f"paket iklan/hitung mundur {countdown} dtk; "
                          "tunggu sampai selesai"}
    if any(c in ctx for c in ("peti", "chest")) and any(
            _norm(l) in ("buka", "open") for l in labels):
        return {"jenis": "popup_peti_iklan", "keyakinan": 0.95,
                "alasan": "popup peti + tombol BUKA: iklan berhadiah "
                          "dibuka dari sini, tidak muncul sendiri"}
    # perpustakaan pola umum: spesifik -> umum, bukti frasa dicatat
    for pola in SCREEN_PATTERNS:
        cocok = [p for p in pola["frasa"] if p in ctx]
        # tombol "Toko" di menu bukan berarti sedang di toko
        if pola["jenis"] == "toko" and len(cocok) < 2 \
                and state not in ("SHOP", "STORE"):
            continue
        # "tap to play" = mulai main, bukan gameplay ketuk
        if pola["jenis"] == "main_ketuk" and (
                "tap to play" in ctx or "ketuk untuk main" in ctx):
            continue
        if cocok:
            return {"jenis": pola["jenis"], "keyakinan": pola["keyakinan"],
                    "alasan": f"pola {pola['jenis']} cocok",
                    "bukti": [f"frasa cocok: {cocok}",
                              f"state={state or '?'} package={package or '?'}"],
                    "tindakan": pola["tindakan"]}
    if state in ("CLAIM",) or any(
            classify_item(l, labels, package, state)["peran"] == "klaim_hadiah"
            for l in labels):
        return {"jenis": "klaim_hadiah", "keyakinan": 0.8,
                "alasan": "ada tombol klaim/ambil hadiah",
                "bukti": [f"state={state or '?'}", "tombol klaim terdeteksi"]}
    if state in ("PLAYING",):
        return {"jenis": "sedang_main", "keyakinan": 0.85,
                "alasan": f"keadaan PLAYING, gerak layar {motion}",
                "bukti": [f"state=PLAYING", f"motion={motion}"]}
    if state in ("GAME_MENU", "MENU"):
        return {"jenis": "menu_game", "keyakinan": 0.8,
                "alasan": "menu utama game", "bukti": [f"state={state}"]}
    if state in ("SHOP", "STORE"):
        return {"jenis": "toko", "keyakinan": 0.8,
                "alasan": "toko; tombol beli terlarang",
                "bukti": [f"state={state}"]}
    if state in ("LOGIN", "LOGIN_WALL"):
        return {"jenis": "dinding_login", "keyakinan": 0.85,
                "alasan": "login = gerbang user, berhenti",
                "bukti": [f"state={state}"]}
    if state in ("LOADING",):
        return {"jenis": "memuat", "keyakinan": 0.8, "alasan": "loading",
                "bukti": ["state=LOADING"]}
    return {"jenis": "tidak_dikenal", "keyakinan": 0.4,
            "alasan": f"state={state or '?'} package={package or '?'}; "
                      "perlu sampel layar lain",
            "bukti": [f"label terlihat: {labels[:6]}"]}


def analyze_screen(screen, game_package=""):
    """Analisis penuh satu layar: jenis + semua kandidat terklasifikasi."""
    package = screen.get("package", "") or ""
    state = screen.get("state", "") or ""
    items = screen.get("items", []) or []
    labels = [i.get("label", "") for i in items]
    kandidat = []
    for i in items:
        k = classify_item(i.get("label", ""), labels, package, state)
        kandidat.append({"label": i.get("label", ""),
                         "x": i.get("x"), "y": i.get("y"),
                         "sumber": i.get("source", ""), **k})
    saldo = None
    for i in items:
        m = BALANCE_RE.search(i.get("label", ""))
        if m:
            saldo = {"teks": i.get("label", ""), "angka": m.group(1),
                     "mata_uang": m.group(2)}
            break
    return {"package": package, "state": state,
            "motion": screen.get("motion"), "countdown": screen.get("countdown"),
            "layar": classify_screen(screen, game_package),
            "kandidat": kandidat, "saldo_terbaca": saldo}


def sidik_tata_letak(observation):
    """Sidik jari tata letak satu layar: himpunan label ternormalisasi
    (tanpa angka saldo yang berubah-ubah). Dipakai mendeteksi game yang
    berubah tampilan dari profil tersimpan."""
    label = sorted({_norm(k["label"]) for k in observation["kandidat"]
                    if k["keamanan"] != "abaikan"
                    and not re.fullmatch(r"[\d.,%x ]+", _norm(k["label"]))})
    return {"jenis": observation["layar"]["jenis"], "label": label}


def tata_letak_berubah(profile, observation):
    """Bandingkan layar sekarang dengan sidik tersimpan untuk jenis yang
    sama. Kemiripan Jaccard < 0,5 = tata letak berubah -> profil perlu
    inspeksi ulang sebelum dipercaya untuk farming."""
    sidik = (profile.get("sidik_tata_letak") or {}).get(
        observation["layar"]["jenis"])
    if not sidik:
        return {"berubah": False, "perlu_inspeksi_ulang": False,
                "alasan": "belum ada sidik tersimpan untuk jenis layar ini"}
    lama = set(sidik.get("label", []))
    baru = set(sidik_tata_letak(observation)["label"])
    if not lama and not baru:
        mirip = 1.0
    elif not lama or not baru:
        mirip = 0.0
    else:
        mirip = len(lama & baru) / len(lama | baru)
    berubah = mirip < 0.5
    return {"berubah": berubah, "perlu_inspeksi_ulang": berubah,
            "kemiripan": round(mirip, 3),
            "alasan": (f"kemiripan label {mirip:.2f} dengan profil; "
                       + ("tata letak berubah, inspeksi ulang dulu"
                          if berubah else "masih sama dengan profil"))}


def deteksi_macet(observations, ambang=4):
    """Layar sama persis >= ambang sampel berturut-turut pada jenis
    memuat/tidak_dikenal = macet, bukan sekadar loading sebentar."""
    tanda = []
    for obs in observations:
        tanda.append((obs["layar"]["jenis"], obs["package"],
                      tuple(sorted(_norm(k["label"])
                                   for k in obs["kandidat"]))))
    run = 1
    for i in range(1, len(tanda)):
        run = run + 1 if tanda[i] == tanda[i - 1] else 1
        if run >= ambang and tanda[i][0] in ("memuat", "tidak_dikenal"):
            return {"macet": True, "jenis": tanda[i][0],
                    "sampel_sama_berturut": run,
                    "alasan": f"{run} sampel identik jenis {tanda[i][0]}; "
                              "tangga pemulihan: Back -> buka ulang game "
                              "-> wake+Home+buka game"}
    return {"macet": False}


# ------------------------------------------------------------- profil game

PERAN_KE_LOOP = {
    "buka_iklan_berhadiah": "cara_buka_iklan_berhadiah",
    "klaim_hadiah": "cara_klaim",
    "lanjut_level": "cara_lanjut",
    "mulai_main": "cara_mulai_main",
    "tutup_iklan": "cara_tutup_iklan",
    "tolak_tawaran": "cara_tolak_tawaran",
}


def build_profile(observations, game_package, sumber="live"):
    """Simpulkan profil cara bermain dari rangkaian analisis layar.

    observations: list hasil analyze_screen (boleh ditambah kunci
    'screenshot' dan 'waktu'). Profil JSON ini yang dipakai mesin/loop
    otak berikutnya: tombol aman + posisi median, tombol terlarang,
    urutan prioritas keputusan, loop permainan, dan hal yang belum
    terverifikasi (jujur, tidak dikarang).
    """
    layar_terlihat = {}
    tombol = {}          # (peran, label ternormalisasi) -> agregat
    saldo_terakhir = None
    for obs in observations:
        jenis = obs["layar"]["jenis"]
        layar_terlihat[jenis] = layar_terlihat.get(jenis, 0) + 1
        if obs.get("saldo_terbaca"):
            saldo_terakhir = obs["saldo_terbaca"]
        for k in obs["kandidat"]:
            if k["keamanan"] in ("abaikan",):
                continue
            kunci = (k["peran"], _norm(k["label"]))
            agg = tombol.setdefault(kunci, {
                "peran": k["peran"], "label": k["label"],
                "keamanan": k["keamanan"], "alasan": k["alasan"],
                "bukti": k.get("bukti", []),
                "keyakinan": k["keyakinan"], "terlihat": 0,
                "posisi_x": [], "posisi_y": []})
            agg["terlihat"] += 1
            agg["keyakinan"] = max(agg["keyakinan"], k["keyakinan"])
            if isinstance(k.get("x"), (int, float)):
                agg["posisi_x"].append(k["x"])
            if isinstance(k.get("y"), (int, float)):
                agg["posisi_y"].append(k["y"])

    daftar_tombol = []
    for agg in tombol.values():
        daftar_tombol.append({
            "peran": agg["peran"], "label": agg["label"],
            "keamanan": agg["keamanan"], "alasan": agg["alasan"],
            "bukti": agg["bukti"],
            "keyakinan": agg["keyakinan"], "terlihat_kali": agg["terlihat"],
            "ketukan_sukses": 0, "ketukan_gagal": 0,
            "posisi_median": {
                "x": statistics.median(agg["posisi_x"]) if agg["posisi_x"] else None,
                "y": statistics.median(agg["posisi_y"]) if agg["posisi_y"] else None},
        })
    daftar_tombol.sort(key=lambda t: (t["keamanan"], -t["keyakinan"],
                                      -t["terlihat_kali"]))

    loop = {}
    for t in daftar_tombol:
        slot = PERAN_KE_LOOP.get(t["peran"])
        if slot and t["keamanan"] == "aman" and slot not in loop:
            loop[slot] = {"label": t["label"], "posisi": t["posisi_median"],
                          "keyakinan": t["keyakinan"], "alasan": t["alasan"]}
    if "popup_peti_iklan" in layar_terlihat:
        loop.setdefault("catatan_iklan",
                        "Iklan berhadiah TIDAK muncul sendiri; dibuka "
                        "manual lewat tombol BUKA pada popup peti.")
    gerakan = {"main_lempar": "ketuk tengah layar untuk melempar "
                               "(hindari tombol atas & overlay STOP)",
               "main_sapuan": "sapuan di area tengah layar",
               "main_ketuk": "ketukan di area main tengah",
               "sedang_main": "gerakan inti belum spesifik; verifikasi "
                              "dari perubahan skor/progres"}
    for jenis, cara in gerakan.items():
        if jenis in layar_terlihat:
            loop.setdefault("main_inti", f"{jenis}: {cara}.")
            break
    loop.setdefault("jebakan_keluar_game",
                    "Ketuk >>/X/CTA bisa melempar ke Play Store/web/app "
                    "asing: deteksi package asing -> Back -> buka paksa "
                    "game -> lanjut. CTA Install/Download/Play Now tidak "
                    "pernah diketuk.")

    belum = []
    if "iklan_berjalan" not in layar_terlihat:
        belum.append("iklan berhadiah belum teramati berjalan; durasi + "
                     "tombol tutupnya belum terverifikasi live")
    if "klaim_hadiah" not in layar_terlihat:
        belum.append("layar klaim sesudah iklan belum teramati")
    if "sedang_main" not in layar_terlihat:
        belum.append("gameplay inti belum teramati; gerakan main belum "
                     "terverifikasi")
    belum.append("reward hanya terbukti bila saldo berubah sebelum/sesudah; "
                 "inspeksi pasif tidak membuktikan reward")

    sidik = {}
    for obs in observations:
        sidik[obs["layar"]["jenis"]] = sidik_tata_letak(obs)
    # chip otak gamer: mekanik + gerakan + strategi dari basis
    # pengetahuan gamer (gamer_brain.json), bukan sekadar pola tombol
    chip = gamer_brain.plan(observations, game_package)
    if chip["mekanik"]:
        loop.setdefault(
            "main_inti",
            f"{chip['nama_mekanik']}: gerakan "
            f"{chip['gerakan'].get('jenis', '?')} "
            f"({chip['gerakan'].get('perintah', '?')}, jeda "
            f"{chip['gerakan'].get('interval_ms', '?')} ms) di "
            f"{chip['gerakan'].get('area_aman', 'area main aman')}.")
    rencana = []
    if "cara_mulai_main" in loop:
        rencana.append(f"mulai: ketuk '{loop['cara_mulai_main']['label']}'")
    if "main_inti" in loop:
        rencana.append("main: " + loop["main_inti"])
    for saran in chip["progres"]["saran"][:2]:
        rencana.append("progres: " + saran)
    if "cara_buka_iklan_berhadiah" in loop:
        rencana.append("iklan berhadiah: ketuk "
                       f"'{loop['cara_buka_iklan_berhadiah']['label']}' "
                       "saat muncul, tunggu hitung mundur habis + min "
                       "12 dtk, tutup dengan X/Tutup (bukan CTA)")
    if "cara_klaim" in loop:
        rencana.append(f"klaim: ketuk '{loop['cara_klaim']['label']}', "
                       "verifikasi saldo berubah")
    if "cara_lanjut" in loop:
        rencana.append(f"lanjut: ketuk '{loop['cara_lanjut']['label']}'")
    rencana.append("terlempar keluar game -> Back -> buka paksa game -> "
                   "lanjut; layar macet -> tangga pemulihan yang sama")
    rencana.append("catat saldo sebelum/sesudah; reward hanya bila "
                   "saldo benar-benar berubah")

    return {
        "format": "jony-game-profile/1",
        "package": game_package,
        "dibuat": datetime.now(timezone.utc).isoformat(),
        "sumber_observasi": sumber,
        "jumlah_observasi": len(observations),
        "layar_terlihat": layar_terlihat,
        "sidik_tata_letak": sidik,
        "perlu_inspeksi_ulang": False,
        "layar_macet": deteksi_macet(observations),
        "riwayat_ketukan": [],
        "rencana_farming": rencana,
        "saldo_terbaca_terakhir": saldo_terakhir,
        "tombol": daftar_tombol,
        "loop_permainan": loop,
        "chip_gamer": chip,
        "urutan_prioritas_keputusan": [
            "1. package asing (Play Store/web/app lain) -> Back, buka paksa game",
            "2. iklan berjalan -> tunggu hitung mundur habis + min 12 dtk",
            "3. tutup iklan/endcard (X/Tutup), jangan CTA Install/Play Now",
            "4. klaim hadiah",
            "5. buka iklan berhadiah (mis. BUKA peti) bila target iklan belum penuh",
            "6. lanjut level / mulai main",
            "7. main inti di area aman layar",
            "TIDAK PERNAH: Tukar/withdraw, beli/bayar, wallet, login, "
            "Install/Download/Play Now",
        ],
        "belum_terverifikasi": belum,
    }


def catat_hasil_ketukan(profile, keputusan, layar_sebelum, layar_sesudah,
                        berubah, saldo_berubah=None):
    """Pembelajaran dari hasil: catat ketukan aman berhasil/gagal ke
    profil per package+layar dan sesuaikan keyakinan tombolnya.
    Sukses menaikkan keyakinan sedikit; gagal menurunkannya lebih
    banyak, dan 2x gagal membuat tombol hati-hati (tidak diketuk lagi
    sampai inspeksi ulang membuktikan sebaliknya)."""
    entri = {"waktu": datetime.now(timezone.utc).isoformat(),
             "package": profile.get("package", ""),
             "layar_sebelum": layar_sebelum, "peran": keputusan.get("peran"),
             "label": keputusan.get("label"), "x": keputusan.get("x"),
             "y": keputusan.get("y"), "berhasil": bool(berubah),
             "layar_sesudah": layar_sesudah}
    profile.setdefault("riwayat_ketukan", []).append(entri)
    for t in profile.get("tombol", []):
        if t["peran"] == keputusan.get("peran") and \
                _norm(t["label"]) == _norm(keputusan.get("label", "")):
            if berubah:
                t["ketukan_sukses"] = t.get("ketukan_sukses", 0) + 1
                t["keyakinan"] = min(0.99, round(t["keyakinan"] + 0.03, 3))
                t.setdefault("bukti", []).append(
                    f"ketukan terverifikasi mengubah layar -> "
                    f"{layar_sesudah}")
            else:
                t["ketukan_gagal"] = t.get("ketukan_gagal", 0) + 1
                t["keyakinan"] = max(0.1, round(t["keyakinan"] - 0.15, 3))
                t.setdefault("bukti", []).append(
                    "ketukan TIDAK mengubah layar")
                if t["ketukan_gagal"] >= 2 and t["keamanan"] == "aman":
                    t["keamanan"] = "hati-hati"
                    t["alasan"] += ("; diturunkan ke hati-hati sesudah "
                                    "2x ketukan gagal")
            break
    # chip gamer belajar juga: timing/interval + pintu iklan membayar
    entri["pembelajaran_chip"] = gamer_brain.adapt(
        profile, keputusan, berubah, saldo_berubah=saldo_berubah)
    return entri


def gabung_profil(lama, baru):
    """Gabung profil lama + hasil inspeksi baru: riwayat ketukan dan
    statistik sukses/gagal dipertahankan, peta tombol/sidik terbaru
    menang, jumlah observasi dijumlah. Profil lama yang tata letaknya
    sudah berubah ditandai perlu inspeksi ulang oleh pemanggil."""
    if not lama or lama.get("package") != baru.get("package"):
        return baru
    hasil = dict(baru)
    hasil["dibuat"] = lama.get("dibuat", baru["dibuat"])
    hasil["jumlah_observasi"] = (lama.get("jumlah_observasi", 0)
                                 + baru.get("jumlah_observasi", 0))
    layar = dict(lama.get("layar_terlihat", {}))
    for k, v in baru.get("layar_terlihat", {}).items():
        layar[k] = layar.get(k, 0) + v
    hasil["layar_terlihat"] = layar
    hasil["riwayat_ketukan"] = (lama.get("riwayat_ketukan", [])
                                + baru.get("riwayat_ketukan", []))
    # pembelajaran chip gamer lama (timing, pintu iklan membayar) menang
    chip_lama = (lama.get("chip_gamer") or {}).get("pembelajaran")
    if chip_lama and hasil.get("chip_gamer"):
        hasil["chip_gamer"]["pembelajaran"] = chip_lama
        gerakan = hasil["chip_gamer"].get("gerakan") or {}
        if gerakan.get("interval_ms"):
            gerakan["interval_ms_efektif"] = int(
                gerakan["interval_ms"]
                * chip_lama.get("faktor_interval", 1.0))
    statistik = {(t["peran"], _norm(t["label"])): t
                 for t in lama.get("tombol", [])}
    for t in hasil["tombol"]:
        lama_t = statistik.get((t["peran"], _norm(t["label"])))
        if lama_t:
            t["ketukan_sukses"] = lama_t.get("ketukan_sukses", 0)
            t["ketukan_gagal"] = lama_t.get("ketukan_gagal", 0)
            if lama_t.get("keamanan") == "hati-hati" and \
                    t["ketukan_gagal"] >= 2:
                t["keamanan"] = "hati-hati"
    return hasil


def decide_next(profile, screen):
    """Keputusan satu langkah dari profil + layar sekarang.

    Mengembalikan {aksi, label, x, y, alasan} atau None (amati saja).
    Dipakai loop otak berikutnya; hanya mengusulkan ketukan AMAN.
    """
    analisis = analyze_screen(screen, profile.get("package", ""))
    jenis = analisis["layar"]["jenis"]
    if jenis == "di_luar_game":
        return {"aksi": "back_lalu_buka_game", "label": None, "x": None,
                "y": None, "alasan": analisis["layar"]["alasan"]}
    if jenis == "iklan_berjalan":
        return {"aksi": "tunggu", "label": None, "x": None, "y": None,
                "alasan": analisis["layar"]["alasan"]}
    if jenis == "dinding_login":
        return {"aksi": "berhenti_minta_user", "label": None, "x": None,
                "y": None, "alasan": "login = gerbang user"}
    if jenis == "toko":
        return {"aksi": "back", "label": None, "x": None, "y": None,
                "alasan": "di toko; kembali, tombol beli terlarang"}
    if jenis == "memuat":
        return {"aksi": "tunggu", "label": None, "x": None, "y": None,
                "alasan": analisis["layar"]["alasan"]}
    # keyakinan layar rendah: amati lagi, jangan menebak ketukan
    if analisis["layar"]["keyakinan"] < 0.5:
        return {"aksi": "amati_lagi", "label": None, "x": None, "y": None,
                "alasan": "keyakinan jenis layar "
                          f"{analisis['layar']['keyakinan']:.2f} < 0,50; "
                          "ambil sampel lagi"}
    # ekonomi iklan chip gamer: pintu bernilai tinggi (peti sesudah
    # level, gandakan hadiah) didahulukan sebelum klaim biasa, karena
    # klaim dulu bisa menghilangkan tawaran gandanya
    labels = [k["label"] for k in analisis["kandidat"]]
    for k in analisis["kandidat"]:
        if k["peran"] == "buka_iklan_berhadiah" and \
                k["keamanan"] == "aman" and \
                k["keyakinan"] >= AMBANG_KEYAKINAN_TAP:
            nilai = gamer_brain.assess_reward_offer(k["label"], labels)
            if nilai["skor_prioritas"] >= 85:
                return {"aksi": "tap", "label": k["label"], "x": k["x"],
                        "y": k["y"], "peran": k["peran"],
                        "alasan": k["alasan"] + "; " + nilai["alasan"],
                        "keyakinan": k["keyakinan"], "bukti": k["bukti"],
                        "nilai_iklan": nilai}
    urutan_peran = ["tutup_iklan", "tolak_izin", "batal_keluar",
                    "klaim_hadiah", "buka_iklan_berhadiah",
                    "tolak_tawaran", "lanjut_level", "mulai_main"]
    for peran in urutan_peran:
        for k in analisis["kandidat"]:
            if k["peran"] == peran and k["keamanan"] == "aman":
                if k["keyakinan"] < AMBANG_KEYAKINAN_TAP:
                    return {"aksi": "amati_lagi", "label": k["label"],
                            "x": None, "y": None, "peran": peran,
                            "alasan": f"keyakinan tombol "
                                      f"{k['keyakinan']:.2f} < "
                                      f"{AMBANG_KEYAKINAN_TAP}; amati lagi, "
                                      "tidak menebak"}
                return {"aksi": "tap", "label": k["label"], "x": k["x"],
                        "y": k["y"], "peran": peran, "alasan": k["alasan"],
                        "keyakinan": k["keyakinan"], "bukti": k["bukti"]}
    # layar gameplay tanpa tombol aman: gerakan mekanik dari chip gamer
    # (ketuk tengah untuk lempar, sapuan tengah untuk potong, dst),
    # bukan sapuan membabi buta untuk semua game
    if jenis in ("sedang_main", "main_lempar", "main_sapuan", "main_ketuk"):
        gerakan = gamer_brain.gesture_command(profile, screen)
        if gerakan:
            return gerakan
    return None


def render_report(profile, observations):
    """Laporan mudah dibaca user; JSON mentah untuk mesin disimpan
    terpisah oleh CLI (--json-out / <profil>.raw.json)."""
    loop = profile["loop_permainan"]
    baris = [f"# Inspeksi mendalam — {profile['package']}",
             f"Observasi: {profile['jumlah_observasi']} layar; "
             f"jenis terlihat: {profile['layar_terlihat']}",
             f"Saldo terbaca terakhir: {profile['saldo_terbaca_terakhir']}"]
    if profile.get("perlu_inspeksi_ulang"):
        baris.append("PERINGATAN: tata letak berubah dari profil lama; "
                     "profil perlu inspeksi ulang sebelum farming.")
    if (profile.get("layar_macet") or {}).get("macet"):
        baris.append(f"LAYAR MACET terdeteksi: "
                     f"{profile['layar_macet']['alasan']}")

    baris += ["", "## Cara main"]
    baris.append(f"- Main inti: {loop.get('main_inti', 'belum teramati')}")
    if "cara_mulai_main" in loop:
        baris.append(f"- Mulai: ketuk '{loop['cara_mulai_main']['label']}'")
    if "cara_lanjut" in loop:
        baris.append(f"- Lanjut level: ketuk "
                     f"'{loop['cara_lanjut']['label']}'")
    baris += ["", "## Pintu iklan berhadiah"]
    if "cara_buka_iklan_berhadiah" in loop:
        p = loop["cara_buka_iklan_berhadiah"]
        baris.append(f"- Ketuk '{p['label']}' di {p['posisi']} "
                     f"(keyakinan {p['keyakinan']:.2f}) — {p['alasan']}")
    else:
        baris.append("- Belum ditemukan; jangan mengarang, inspeksi "
                     "layar lain (popup peti/hadiah, tombol tonton iklan).")
    if "catatan_iklan" in loop:
        baris.append(f"- {loop['catatan_iklan']}")
    baris += ["", "## Cara klaim"]
    if "cara_klaim" in loop:
        baris.append(f"- Ketuk '{loop['cara_klaim']['label']}'; reward "
                     "hanya terbukti bila saldo berubah.")
    else:
        baris.append("- Layar klaim belum teramati.")
    baris += ["", "## Tombol terlarang (tidak pernah diketuk)"]
    terlarang = [t for t in profile["tombol"]
                 if t["keamanan"] == "terlarang"]
    baris += [f"- '{t['label']}' = {t['peran']} — {t['alasan']}"
              for t in terlarang] or ["- (tidak terlihat di sampel ini)"]
    baris.append("- Selalu terlarang di game mana pun: Tukar/withdraw, "
                 "beli/bayar, wallet, login, Install/Download/Play Now.")
    baris += ["", "## Jebakan & cara kembali",
              f"- {loop.get('jebakan_keluar_game', '')}",
              "- Popup izin/notifikasi: tolak; memberi izin = user.",
              "- Dialog keluar: ketuk Tidak/Batal.",
              "- Layar macet/loading lama: Back -> buka ulang game -> "
              "wake+Home+buka game."]
    chip = profile.get("chip_gamer") or {}
    if chip:
        gerakan = chip.get("gerakan") or {}
        baris += ["", "## Chip otak gamer",
                  f"- Mekanik terdeteksi: {chip.get('nama_mekanik')} "
                  f"(keyakinan {chip.get('keyakinan_mekanik')}); "
                  f"bukti: {'; '.join(chip.get('bukti_mekanik', []))}",
                  f"- Gerakan inti: {gerakan.get('jenis', '?')} "
                  f"perintah {gerakan.get('perintah', '?')}, jeda "
                  f"{gerakan.get('interval_ms_efektif') or gerakan.get('interval_ms', '?')} ms, "
                  f"area aman: {gerakan.get('area_aman', '?')}",
                  f"- Catatan gerakan: {gerakan.get('catatan', '')}"]
        if chip.get("pintu_iklan_game"):
            baris.append(f"- Pintu iklan game ini: "
                         f"{chip['pintu_iklan_game']}")
        baris += [f"- Strategi genre: {s}"
                  for s in chip.get("strategi_genre", [])]
        baris += [f"- Risiko genre: {s}"
                  for s in chip.get("risiko_genre", [])]
        baris += [f"- Saran progres: {s}" for s in
                  (chip.get("progres") or {}).get("saran", [])]
        baris.append("- Ekonomi iklan: "
                     + (chip.get("ekonomi_iklan") or {})
                     .get("kapan_layak", ""))
        belajar = chip.get("pembelajaran") or {}
        baris.append(f"- Pembelajaran: gerakan sukses/gagal "
                     f"{belajar.get('gerakan_sukses', 0)}/"
                     f"{belajar.get('gerakan_gagal', 0)}, faktor "
                     f"interval x{belajar.get('faktor_interval', 1.0)}, "
                     f"pintu terbukti membayar: "
                     f"{belajar.get('pintu_iklan_terbukti_membayar', [])}")
    baris += ["", "## Rencana farming"] + \
             [f"{i}. {r}" for i, r in
              enumerate(profile.get("rencana_farming", []), 1)]
    baris += ["", "## Tombol terpetakan (keyakinan + bukti)"]
    for t in profile["tombol"]:
        pos = t["posisi_median"]
        baris.append(f"- [{t['keamanan']}] '{t['label']}' = {t['peran']} "
                     f"di ({pos['x']}%, {pos['y']}%), keyakinan "
                     f"{t['keyakinan']:.2f}, terlihat {t['terlihat_kali']}x, "
                     f"ketukan sukses/gagal "
                     f"{t.get('ketukan_sukses', 0)}/{t.get('ketukan_gagal', 0)}"
                     f" — {t['alasan']} Bukti: {'; '.join(t.get('bukti', []))}")
    if profile.get("riwayat_ketukan"):
        baris += ["", "## Riwayat ketukan terverifikasi"]
        for r in profile["riwayat_ketukan"][-10:]:
            baris.append(f"- {r['layar_sebelum']} ketuk '{r['label']}' "
                         f"({r['peran']}) -> "
                         f"{'berhasil' if r['berhasil'] else 'GAGAL'} "
                         f"ke {r['layar_sesudah']}")
    baris += ["", "## Prioritas keputusan"] + \
             [f"- {p}" for p in profile["urutan_prioritas_keputusan"]]
    baris += ["", "## Belum terverifikasi (jujur)"] + \
             [f"- {b}" for b in profile["belum_terverifikasi"]]
    return "\n".join(baris) + "\n"


# -------------------------------------------------------------------- CLI

def _signature(screen):
    return (screen.get("package", "") + "|" + screen.get("state", "") + "|" +
            ",".join(sorted(_norm(i.get("label", ""))
                            for i in screen.get("items", []))))


def inspect_live(phone, game, samples, interval, shots_dir, probe_safe,
                 max_probes, open_game):
    if open_game:
        phone.cmd("open:" + game)
        time.sleep(3)
    observations = []
    probes = []
    for n in range(samples):
        screen = phone.get_json("/screen")
        obs = analyze_screen(screen, game)
        obs["waktu"] = datetime.now(timezone.utc).isoformat()
        if shots_dir:
            os.makedirs(shots_dir, exist_ok=True)
            path = os.path.join(shots_dir, f"layar-{n:02d}.png")
            try:
                with open(path, "wb") as f:
                    f.write(phone.get_bytes("/screenshot"))
                obs["screenshot"] = path
            except Exception as e:  # screenshot gagal != inspeksi gagal
                obs["screenshot_error"] = str(e)
        observations.append(obs)
        print(f"[{n + 1}/{samples}] {obs['layar']['jenis']} "
              f"pkg={obs['package']} state={obs['state']}", file=sys.stderr)
        if n + 1 < samples:
            time.sleep(interval)

    if probe_safe:
        # Satu ketukan aman per putaran, diverifikasi perubahan layar.
        # Kandidat terlarang/hati-hati tidak pernah masuk daftar ini.
        for _ in range(max_probes):
            screen = phone.get_json("/screen")
            profile_now = build_profile(observations, game)
            keputusan = decide_next(profile_now, screen)
            if not keputusan or keputusan["aksi"] != "tap":
                probes.append({"hasil": "tidak_ada_ketukan_aman",
                               "keputusan": keputusan})
                break
            sebelum = _signature(screen)
            phone.cmd(f"tap:{keputusan['x']},{keputusan['y']}")
            time.sleep(2.5)
            sesudah_screen = phone.get_json("/screen")
            berubah = _signature(sesudah_screen) != sebelum
            obs = analyze_screen(sesudah_screen, game)
            observations.append(obs)
            probes.append({"ketuk": keputusan, "layar_berubah": berubah,
                           "layar_sebelum": analyze_screen(
                               screen, game)["layar"]["jenis"],
                           "layar_sesudah": obs["layar"]["jenis"],
                           "package_sesudah": obs["package"]})
            print(f"[probe] ketuk '{keputusan['label']}' "
                  f"({keputusan['peran']}) -> berubah={berubah} "
                  f"layar={obs['layar']['jenis']}", file=sys.stderr)
            if not berubah:
                break  # jangan mengulang ketukan yang tidak berpengaruh
    return observations, probes


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--token", default=os.environ.get("JONY_PHONE_TOKEN", ""))
    ap.add_argument("--game", default="com.fruit.slicerush")
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--interval", type=float, default=2.0)
    ap.add_argument("--shots", default="", help="folder screenshot per sampel")
    ap.add_argument("--open-game", action="store_true",
                    help="buka game dari VM sebelum inspeksi")
    ap.add_argument("--probe-safe", action="store_true",
                    help="uji ketuk HANYA kandidat aman, terverifikasi")
    ap.add_argument("--max-probes", type=int, default=3)
    ap.add_argument("--fixture", default="",
                    help="file JSON layar (/screen atau list-nya) untuk "
                         "analisis offline tanpa HP")
    ap.add_argument("--out", default="",
                    help="path profil JSON (bawaan profiles/<package>.json)")
    ap.add_argument("--report", default="", help="path laporan markdown")
    ap.add_argument("--json-out", default="",
                    help="path JSON mentah {profil, observasi} untuk mesin "
                         "(bawaan <profil>.raw.json)")
    ap.add_argument("--no-merge", action="store_true",
                    help="jangan gabung profil lama (riwayat ketukan "
                         "dibuang); bawaan digabung")
    a = ap.parse_args()

    if a.fixture:
        with open(a.fixture, encoding="utf-8") as f:
            data = json.load(f)
        screens = data if isinstance(data, list) else [data]
        observations = [analyze_screen(s, a.game) for s in screens]
        probes = []
    else:
        if not a.token:
            print("Token wajib untuk inspeksi live: --token <token dari "
                  "aplikasi HP> (atau --fixture untuk offline)",
                  file=sys.stderr)
            return 2
        phone = Phone(a.token)
        try:
            observations, probes = inspect_live(
                phone, a.game, a.samples, a.interval, a.shots,
                a.probe_safe, a.max_probes, a.open_game)
        except Exception as e:
            print(f"Connector HP belum terjangkau: {e}\nCek: aplikasi "
                  "terpasang & Aksesibilitas ON, Tailscale HP aktif, "
                  "token benar.", file=sys.stderr)
            return 1

    profile = build_profile(observations, a.game,
                            sumber="fixture" if a.fixture else "live")
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "profiles", a.game + ".json")
    lama = None
    if not a.no_merge and os.path.exists(out):
        try:
            with open(out, encoding="utf-8") as f:
                lama = json.load(f)
        except (OSError, ValueError):
            lama = None
    if lama:
        # tata letak berubah dari profil lama -> tandai sebelum digabung
        for obs in observations:
            cek = tata_letak_berubah(lama, obs)
            if cek["perlu_inspeksi_ulang"]:
                profile["perlu_inspeksi_ulang"] = True
                profile["alasan_inspeksi_ulang"] = cek["alasan"]
                print(f"PERINGATAN tata letak berubah: {cek['alasan']}",
                      file=sys.stderr)
                break
        profile = gabung_profil(lama, profile)
    if probes:
        profile["uji_ketuk_aman"] = probes
        for p in probes:
            if "ketuk" in p:
                catat_hasil_ketukan(
                    profile, p["ketuk"],
                    p.get("layar_sebelum", "?"), p["layar_sesudah"],
                    p["layar_berubah"])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=2)
    json_out = a.json_out or out.replace(".json", ".raw.json")
    with open(json_out, "w", encoding="utf-8") as f:
        json.dump({"profil": profile, "observasi": observations}, f,
                  ensure_ascii=False, indent=2)
    print(f"JSON mentah: {json_out}", file=sys.stderr)
    report = render_report(profile, observations)
    if a.report:
        with open(a.report, "w", encoding="utf-8") as f:
            f.write(report)
    print(report)
    print(f"Profil tersimpan: {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
