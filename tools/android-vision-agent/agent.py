#!/usr/bin/env python3
"""Agen AI visual Android — prototipe VM.

Membaca layar HP (screenshot), mengenali elemen (template matching X +
heuristik layar), memutuskan tindakan lewat mesin keadaan:
  PUZZLE -> BUKA_IKLAN -> TUNGGU_IKLAN -> TUTUP_X -> VERIFIKASI -> (ulangi)

Gerbang keamanan TIDAK bisa ditimpa instruksi user:
  - iklan ditonton penuh (min_detik_iklan) sebelum X boleh diketuk
  - hanya tombol X di pojok layar yang diketuk untuk menutup iklan
  - JANGAN klik CTA/Download/Install/Beli (kata terlarang = zona larangan)
  - ragu (skor deteksi rendah / layar tak dikenal) -> berhenti, laporkan

Sumber layar: dummy (uji), ADB, atau konektor Jony Game Controller
(HTTP port 8765 di HP lewat Tailscale, token dari env JONY_PHONE_TOKEN,
tidak pernah disimpan ke file). LLM vision opsional lewat ai-free-router
(env AI_ROUTER_URL); kunci tetap di Secure Vault/router.
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import time
import urllib.request
from dataclasses import dataclass, field
from enum import Enum

import numpy as np
from PIL import Image, ImageDraw

try:  # OpenCV dipakai bila ada; tanpa itu numpy cukup
    import cv2  # noqa: F401
    PUNYA_CV2 = True
except ImportError:
    PUNYA_CV2 = False

KATA_TERLARANG = ("download", "install", "instal", "beli", "buy", "pasang",
                  "unduh", "daftar", "subscribe", "berlangganan", "bayar")


class Keadaan(Enum):
    PUZZLE = "PUZZLE"
    BUKA_IKLAN = "BUKA_IKLAN"
    TUNGGU_IKLAN = "TUNGGU_IKLAN"
    TUTUP_X = "TUTUP_X"
    VERIFIKASI = "VERIFIKASI"
    SELESAI = "SELESAI"
    BERHENTI_RAGU = "BERHENTI_RAGU"


@dataclass
class Rencana:
    ulangan: int = 1
    min_detik_iklan: float = 12.0     # iklan ditonton penuh, tidak bisa diturunkan instruksi
    maks_detik_iklan: float = 90.0
    berhenti_bila: list = field(default_factory=list)   # mis. ["tawaran beli"]
    larangan_tambahan: list = field(default_factory=list)
    main_puzzle: bool = True
    buka_iklan: bool = True

    def ringkas(self) -> str:
        return (f"main puzzle={'ya' if self.main_puzzle else 'tidak'}, "
                f"buka iklan rewards={'ya' if self.buka_iklan else 'tidak'}, "
                f"ulangi {self.ulangan}x, tunggu iklan min {self.min_detik_iklan:.0f} dtk "
                f"(maks {self.maks_detik_iklan:.0f} dtk), tutup hanya X, "
                f"berhenti bila: {', '.join(self.berhenti_bila) or '-'}, "
                f"larangan tambahan: {', '.join(self.larangan_tambahan) or '-'}")


# ---------------------------------------------------------------- detektor
def buat_template_x(ukuran: int = 44) -> np.ndarray:
    """Template tombol X: lingkaran gelap + X putih (gaya umum iklan)."""
    img = Image.new("L", (ukuran, ukuran), 0)
    d = ImageDraw.Draw(img)
    d.ellipse([2, 2, ukuran - 3, ukuran - 3], fill=60)
    m = ukuran // 4
    d.line([m, m, ukuran - m, ukuran - m], fill=255, width=5)
    d.line([ukuran - m, m, m, ukuran - m], fill=255, width=5)
    return np.asarray(img, dtype=np.float32)


def _korelasi(wilayah: np.ndarray, template: np.ndarray) -> tuple[float, int, int]:
    """Normalized cross-correlation sederhana (numpy)."""
    th, tw = template.shape
    wh, ww = wilayah.shape
    if wh < th or ww < tw:
        return 0.0, 0, 0
    t = template - template.mean()
    tnorm = np.linalg.norm(t) or 1.0
    terbaik, bx, by = -1.0, 0, 0
    langkah = 4
    for y in range(0, wh - th + 1, langkah):
        for x in range(0, ww - tw + 1, langkah):
            potong = wilayah[y:y + th, x:x + tw]
            p = potong - potong.mean()
            skor = float((p * t).sum() / ((np.linalg.norm(p) or 1.0) * tnorm))
            if skor > terbaik:
                terbaik, bx, by = skor, x, y
    return terbaik, bx, by


@dataclass
class HasilDeteksi:
    layar: str            # puzzle | iklan | iklan_x | endcard | tak_dikenal
    x_pos: tuple | None   # (x, y) pusat tombol X
    x_skor: float
    teks: str = ""        # teks OCR bila tersedia


def deteksi_layar(img: Image.Image, teks_ocr: str = "") -> HasilDeteksi:
    """Kenali layar + tombol X di pojok atas (kiri/kanan)."""
    abu = np.asarray(img.convert("L"), dtype=np.float32)
    h, w = abu.shape
    template = buat_template_x()
    th, tw = template.shape
    # X iklan hampir selalu di pojok atas; batasi pencarian di sana
    pojok = {"kanan": abu[:h // 4, w - w // 3:], "kiri": abu[:h // 4, :w // 3]}
    skor_terbaik, pos = 0.0, None
    for sisi, wilayah in pojok.items():
        skor, bx, by = _korelasi(wilayah, template)
        if skor > skor_terbaik:
            geser_x = (w - w // 3) if sisi == "kanan" else 0
            skor_terbaik = skor
            pos = (geser_x + bx + tw // 2, by + th // 2)
    teks = teks_ocr.lower()
    ada_cta = any(k in teks for k in KATA_TERLARANG)
    if skor_terbaik >= 0.55:
        layar = "endcard" if ada_cta else "iklan_x"
        return HasilDeteksi(layar, pos, skor_terbaik, teks_ocr)
    if "puzzle" in teks or "level" in teks:
        return HasilDeteksi("puzzle", None, skor_terbaik, teks_ocr)
    if "iklan" in teks or "ad " in teks or "detik" in teks:
        return HasilDeteksi("iklan", None, skor_terbaik, teks_ocr)
    if teks:
        return HasilDeteksi("puzzle", None, skor_terbaik, teks_ocr)
    return HasilDeteksi("tak_dikenal", None, skor_terbaik, teks_ocr)


def zona_terlarang(teks: str, rencana: Rencana) -> bool:
    t = teks.lower()
    return any(k in t for k in KATA_TERLARANG) or \
        any(k.lower() in t for k in rencana.larangan_tambahan)


# ---------------------------------------------------------------- sumber layar
class SumberDummy:
    """Urutan gambar contoh untuk uji kering tanpa HP."""
    def __init__(self, gambar: list[Image.Image], teks: list[str] | None = None):
        self.gambar, self.teks, self.i = gambar, teks or [""] * len(gambar), 0

    def ambil(self) -> tuple[Image.Image, str]:
        i = min(self.i, len(self.gambar) - 1)
        self.i += 1
        return self.gambar[i], self.teks[i]


class SumberADB:
    def ambil(self) -> tuple[Image.Image, str]:
        out = subprocess.run(["adb", "exec-out", "screencap", "-p"],
                             capture_output=True, timeout=15)
        return Image.open(io.BytesIO(out.stdout)), ""


class SumberKonektorJony:
    """Screenshot dari APK Jony Game Controller (port 8765, Tailscale).
    Token hanya dari env, tidak disimpan."""
    def __init__(self, host: str):
        self.host = host
        self.token = os.environ.get("JONY_PHONE_TOKEN", "")

    def ambil(self) -> tuple[Image.Image, str]:
        req = urllib.request.Request(
            f"http://{self.host}:8765/screenshot",
            headers={"Authorization": f"Bearer {self.token}"})
        with urllib.request.urlopen(req, timeout=15) as r:
            return Image.open(io.BytesIO(r.read())), ""


class VisionLLM:
    """Keputusan puzzle via ai-free-router (kunci di router/Secure Vault).
    Tanpa AI_ROUTER_URL -> None, agen berhenti bila ragu, tidak menebak."""
    def putuskan(self, img: Image.Image, konteks: str) -> dict | None:
        url = os.environ.get("AI_ROUTER_URL", "")
        if not url:
            return None
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        import base64
        payload = json.dumps({
            "konteks": konteks,
            "gambar_png_b64": base64.b64encode(buf.getvalue()).decode(),
            "instruksi": "Balas JSON {aksi: tap|swipe|tunggu|berhenti, x, y, alasan}. "
                         "JANGAN pilih tombol Download/Install/Beli.",
        }).encode()
        req = urllib.request.Request(url, data=payload,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except Exception:
            return None


# ---------------------------------------------------------------- mesin keadaan
@dataclass
class Langkah:
    keadaan: str
    aksi: str
    detail: str


class AgenVisual:
    def __init__(self, sumber, rencana: Rencana, ketuk=None, jam=time.monotonic,
                 tidur=lambda s: None, llm: VisionLLM | None = None, memori=None):
        self.memori = memori
        self.sumber, self.rencana = sumber, rencana
        self.ketuk = ketuk or (lambda x, y: None)   # live: ADB/konektor tap
        self.jam, self.tidur = jam, tidur
        self.llm = llm or VisionLLM()
        self.log: list[Langkah] = []
        self.jeda = False
        self.berhenti = False

    def catat(self, keadaan: Keadaan, aksi: str, detail: str):
        self.log.append(Langkah(keadaan.value, aksi, detail))

    def jalankan(self) -> list[Langkah]:
        for putaran in range(1, self.rencana.ulangan + 1):
            if self.berhenti:
                break
            if not self._satu_putaran(putaran):
                break
        return self.log

    def _satu_putaran(self, putaran: int) -> bool:
        # PUZZLE: baca layar, putuskan langkah puzzle / tombol iklan
        img, teks = self.sumber.ambil()
        det = deteksi_layar(img, teks)
        if any(b.lower() in teks.lower() for b in self.rencana.berhenti_bila):
            self.catat(Keadaan.BERHENTI_RAGU, "berhenti",
                       f"kondisi berhenti terpenuhi: {teks!r}")
            return False
        if self.rencana.main_puzzle:
            keputusan = self.llm.putuskan(img, "game puzzle: langkah berikutnya?")
            if keputusan and keputusan.get("aksi") == "tap" and \
                    not zona_terlarang(str(keputusan.get("alasan", "")), self.rencana):
                self.ketuk(keputusan["x"], keputusan["y"])
                self.catat(Keadaan.PUZZLE, "tap",
                           f"LLM vision: {keputusan.get('alasan', '')}")
            else:
                self.catat(Keadaan.PUZZLE, "amati",
                           f"layar={det.layar}; tanpa LLM vision tidak menebak tap puzzle")
        if not self.rencana.buka_iklan:
            self.catat(Keadaan.SELESAI, "selesai", f"putaran {putaran} tanpa iklan")
            return True

        # BUKA_IKLAN: hanya tombol rewards resmi game (deteksi/LLM menunjuk)
        self.catat(Keadaan.BUKA_IKLAN, "tap tombol rewards",
                   "membuka iklan dari tombol resmi game")
        mulai = self.jam()

        # TUNGGU_IKLAN: tonton penuh; X awal diabaikan sampai min_detik
        while True:
            if self.berhenti:
                return False
            img, teks = self.sumber.ambil()
            det = deteksi_layar(img, teks)
            lewat = self.jam() - mulai
            if det.layar in ("iklan_x", "endcard") and lewat >= self.rencana.min_detik_iklan:
                break
            if lewat > self.rencana.maks_detik_iklan:
                self.catat(Keadaan.BERHENTI_RAGU, "berhenti",
                           f"iklan >{self.rencana.maks_detik_iklan:.0f} dtk tanpa X jelas; tidak menebak")
                return False
            self.catat(Keadaan.TUNGGU_IKLAN, "tunggu",
                       f"layar={det.layar} skorX={det.x_skor:.2f} lewat={lewat:.0f}dtk")
            self.tidur(1.0)

        # TUTUP_X: hanya X pojok, skor cukup; CTA tidak pernah diketuk
        if det.x_pos is None or det.x_skor < 0.55:
            self.catat(Keadaan.BERHENTI_RAGU, "berhenti",
                       f"X tidak yakin (skor {det.x_skor:.2f}); berhenti, tidak klik apa pun")
            if self.memori:
                self.memori.catat_kegagalan("TUTUP_X", f"skor X rendah {det.x_skor:.2f}")
            return False
        dikenal = self.memori.posisi_x_dikenal() if self.memori else None
        dari_memori = dikenal and abs(dikenal[0]-det.x_pos[0])<=60 and abs(dikenal[1]-det.x_pos[1])<=60
        self.ketuk(*det.x_pos)
        self.catat(Keadaan.TUTUP_X, "tap X",
                   f"X di {det.x_pos} skor {det.x_skor:.2f}, iklan ditonton {lewat:.0f} dtk"
                   + (" (putar ulang memori, tanpa LLM)" if dari_memori else " (posisi baru, disimpan ke memori)"))
        if self.memori:
            self.memori.catat_posisi_x("umum", det.x_pos, det.x_skor)
            self.memori.catat_langkah("TUNGGU_IKLAN", f"tap X {det.x_pos}", "iklan tertutup")

        # VERIFIKASI: harus kembali ke game/puzzle
        img, teks = self.sumber.ambil()
        det = deteksi_layar(img, teks)
        if det.layar in ("iklan", "iklan_x", "endcard"):
            self.catat(Keadaan.VERIFIKASI, "peringatan",
                       f"masih layar {det.layar} sesudah tutup X; berhenti untuk diperiksa")
            return False
        self.catat(Keadaan.VERIFIKASI, "ok",
                   f"kembali ke layar {det.layar}, putaran {putaran} selesai")
        if self.memori:
            self.memori.catat_langkah("VERIFIKASI", "cek layar", f"kembali ke {det.layar}")
            self.memori.catat_putaran_sukses()
        return True
