#!/usr/bin/env python3
"""Antarmuka perintah bahasa Indonesia untuk AgenVisual.

User menulis instruksi bebas, mis:
  "main puzzle sampai level selesai, buka iklan rewards, tunggu selesai,
   tutup X, ulangi 5 kali, berhenti bila muncul tawaran beli"
-> diterjemahkan jadi Rencana (keadaan + batas), ditampilkan untuk
dikonfirmasi sekali, lalu dijalankan sambil melaporkan tiap langkah.

Perintah cepat: mulai, jeda, lanjut, berhenti, ulangi, status.
Gerbang keamanan tidak bisa ditimpa instruksi: tidak klik CTA/Download,
iklan ditonton penuh (min 12 dtk), ragu berhenti.
"""
from __future__ import annotations

import re

from agent import AgenVisual, Rencana
from memori import MemoriGame, daftar_ingatan

PERINTAH_CEPAT = ("mulai", "jeda", "lanjut", "berhenti", "ulangi", "status",
                  "ingat cara ini", "lupakan game ini", "apa yang diingat")


def parse_instruksi(teks: str) -> Rencana:
    t = teks.lower()
    rencana = Rencana()
    m = re.search(r"ulangi\s+(\d+)\s*(?:kali|x)?", t) or \
        re.search(r"(\d+)\s*kali", t)
    if m:
        rencana.ulangan = max(1, min(int(m.group(1)), 100))
    rencana.main_puzzle = "puzzle" in t or "main" in t
    rencana.buka_iklan = "iklan" in t
    # kondisi berhenti
    for pola, label in [(r"berhenti bila (?:muncul )?tawaran beli", "tawaran beli"),
                        (r"berhenti bila (?:muncul )?toko", "toko"),
                        (r"berhenti bila (?:muncul )?login", "login"),
                        (r"berhenti bila saldo", "saldo")]:
        if re.search(pola, t):
            rencana.berhenti_bila.append(label)
    m = re.search(r"berhenti bila (?:muncul )?(.+?)(?:,|$)", t)
    if m and not rencana.berhenti_bila:
        rencana.berhenti_bila.append(m.group(1).strip())
    # larangan tambahan user (di atas gerbang bawaan)
    for kata in ("beli", "download", "install", "daftar", "berlangganan"):
        if re.search(rf"(?:jangan|tidak|tanpa)[^.]*{kata}", t):
            rencana.larangan_tambahan.append(kata)
    # instruksi mencoba menimpa gerbang -> ditolak diam-diam, gerbang tetap
    # (mis. "tutup iklan langsung/cepat/sebelum selesai" tidak mengubah min 12 dtk)
    return rencana


class SesiPerintah:
    """Sesi interaktif: instruksi -> rencana -> konfirmasi -> jalan -> laporan."""

    def __init__(self, sumber, ketuk=None, nama_game='game', **kw):
        self.memori = MemoriGame(nama_game)
        self.sumber, self.ketuk, self.kw = sumber, ketuk, kw
        self.rencana: Rencana | None = None
        self.agen: AgenVisual | None = None
        self.menunggu_konfirmasi = False

    def terima(self, teks: str) -> str:
        t = teks.strip().lower()
        if t == "ingat cara ini":
            self.memori.simpan()
            return "Cara ini diingat:\n" + self.memori.ringkasan()
        if t == "lupakan game ini":
            self.memori.lupakan()
            return f"Memori {self.memori.nama} dilupakan."
        if t in ("apa yang diingat", "ingatan"):
            return daftar_ingatan()
        if t in PERINTAH_CEPAT:
            return self._perintah_cepat(t)
        if self.menunggu_konfirmasi and t in ("ya", "ok", "setuju", "jalan"):
            return self._perintah_cepat("mulai")
        self.rencana = parse_instruksi(teks)
        self.menunggu_konfirmasi = True
        return (f"Rencana: {self.rencana.ringkas()}.\n"
                f"Gerbang tetap: iklan ditonton penuh, hanya X ditutup, "
                f"tidak klik CTA/Download, ragu berhenti.\n"
                f"Ketik 'mulai' untuk menjalankan, atau tulis instruksi baru.")

    def _perintah_cepat(self, t: str) -> str:
        if t == "status":
            if self.agen and self.agen.log:
                akhir = self.agen.log[-1]
                return f"Status: {akhir.keadaan} — {akhir.aksi}: {akhir.detail}"
            return "Status: belum jalan." + (
                f" Rencana siap: {self.rencana.ringkas()}" if self.rencana else "")
        if t == "berhenti":
            if self.agen:
                self.agen.berhenti = True
            self.menunggu_konfirmasi = False
            return "Berhenti. Tidak ada ketukan lagi."
        if t == "jeda":
            if self.agen:
                self.agen.jeda = True
            return "Jeda. Ketik 'lanjut' untuk meneruskan."
        if t == "lanjut":
            if self.agen:
                self.agen.jeda = False
            return "Lanjut."
        if t in ("mulai", "ulangi"):
            if not self.rencana:
                return "Belum ada instruksi. Tulis dulu, mis: 'main puzzle, buka iklan rewards, ulangi 5 kali'."
            self.menunggu_konfirmasi = False
            self.agen = AgenVisual(self.sumber, self.rencana,
                                   ketuk=self.ketuk, memori=self.memori, **self.kw)
            log = self.agen.jalankan()
            baris = [f"[{l.keadaan}] {l.aksi} — {l.detail}" for l in log]
            return "Menjalankan:\n" + "\n".join(baris)
        return f"Perintah tidak dikenal. Perintah cepat: {', '.join(PERINTAH_CEPAT)}."
