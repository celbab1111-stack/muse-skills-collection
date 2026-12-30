#!/usr/bin/env python3
"""Memori prosedural per game untuk AgenVisual.

Menyimpan urutan langkah yang berhasil (keadaan layar -> tindakan -> hasil),
posisi X per jaringan iklan, template tombol terverifikasi (file PNG),
dan kegagalan yang harus dihindari. Jalan berikutnya memutar ulang dari
memori dulu (cepat, tanpa LLM); LLM vision hanya bila layar berubah /
tidak dikenal; hasilnya memperbarui memori.

File: memory/<nama-game>.json + memory/templates/<nama-game>-*.png
Tidak menyimpan token/kunci apa pun.
"""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

from PIL import Image

BASE = Path(__file__).parent / "memory"


def _slug(nama: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", nama.lower()).strip("-") or "game"


class MemoriGame:
    def __init__(self, nama_game: str, base: Path = BASE):
        self.nama = nama_game
        self.base = base
        self.path = base / f"{_slug(nama_game)}.json"
        self.data = {"game": nama_game, "langkah_berhasil": [],
                     "posisi_x": {}, "kegagalan": [], "template": [],
                     "putaran_sukses": 0, "diperbarui": None}
        if self.path.exists():
            self.data.update(json.loads(self.path.read_text()))

    def simpan(self):
        self.base.mkdir(parents=True, exist_ok=True)
        self.data["diperbarui"] = time.strftime("%Y-%m-%d %H:%M:%S")
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=1))

    def lupakan(self):
        if self.path.exists():
            self.path.unlink()
        self.data = {"game": self.nama, "langkah_berhasil": [], "posisi_x": {},
                     "kegagalan": [], "template": [], "putaran_sukses": 0,
                     "diperbarui": None}

    # ---------------------------------------------------------- pencatatan
    def catat_langkah(self, keadaan: str, aksi: str, hasil: str):
        self.data["langkah_berhasil"].append(
            {"keadaan": keadaan, "aksi": aksi, "hasil": hasil})
        self.simpan()

    def catat_posisi_x(self, jaringan: str, pos: tuple, skor: float):
        self.data["posisi_x"][jaringan] = {"x": pos[0], "y": pos[1],
                                           "skor": round(skor, 3)}
        self.simpan()

    def catat_kegagalan(self, keadaan: str, sebab: str):
        self.data["kegagalan"].append({"keadaan": keadaan, "sebab": sebab})
        self.simpan()

    def catat_putaran_sukses(self):
        self.data["putaran_sukses"] += 1
        self.simpan()

    def simpan_template(self, nama: str, img: Image.Image) -> str:
        folder = self.base / "templates"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{_slug(self.nama)}-{_slug(nama)}.png"
        img.save(path)
        if str(path) not in self.data["template"]:
            self.data["template"].append(str(path))
            self.simpan()
        return str(path)

    # ---------------------------------------------------------- pemutaran ulang
    def posisi_x_dikenal(self, jaringan: str = "umum") -> tuple | None:
        p = self.data["posisi_x"].get(jaringan) or \
            next(iter(self.data["posisi_x"].values()), None)
        return (p["x"], p["y"]) if p else None

    def hindari(self, keadaan: str) -> list[str]:
        return [k["sebab"] for k in self.data["kegagalan"]
                if k["keadaan"] == keadaan]

    def ringkasan(self) -> str:
        d = self.data
        if not d["langkah_berhasil"] and not d["posisi_x"]:
            return f"{self.nama}: belum ada yang diingat."
        baris = [f"{self.nama}: {d['putaran_sukses']} putaran sukses, "
                 f"{len(d['langkah_berhasil'])} langkah berhasil diingat, "
                 f"{len(d['kegagalan'])} kegagalan dihindari, "
                 f"{len(d['template'])} template tombol."]
        for jaringan, p in d["posisi_x"].items():
            baris.append(f"  posisi X {jaringan}: ({p['x']},{p['y']}) skor {p['skor']}")
        for langkah in d["langkah_berhasil"][-5:]:
            baris.append(f"  {langkah['keadaan']} -> {langkah['aksi']} -> {langkah['hasil']}")
        return "\n".join(baris)


def daftar_ingatan(base: Path = BASE) -> str:
    if not base.exists():
        return "Belum ada game yang diingat."
    hasil = []
    for path in sorted(base.glob("*.json")):
        m = MemoriGame(json.loads(path.read_text()).get("game", path.stem), base)
        hasil.append(m.ringkasan())
    return "\n".join(hasil) or "Belum ada game yang diingat."
