#!/usr/bin/env python3
"""Uji kering dummy: layar puzzle -> iklan hitung mundur -> iklan X ->
endcard CTA -> kembali puzzle. Membuktikan deteksi X, mesin keadaan,
parser perintah Indonesia, dan memori simpan->putar ulang->perbarui."""
from PIL import Image, ImageDraw

from agent import SumberDummy, deteksi_layar
from perintah import SesiPerintah, parse_instruksi

W, H = 540, 960


def layar_puzzle():
    img = Image.new("RGB", (W, H), (30, 90, 160))
    d = ImageDraw.Draw(img)
    for i in range(6):
        for j in range(8):
            d.rounded_rectangle([30 + i * 82, 200 + j * 82, 100 + i * 82, 270 + j * 82],
                                12, fill=(240, 180, 60))
    d.rounded_rectangle([150, 60, 390, 130], 16, fill=(60, 200, 90))
    d.text((185, 88), "IKLAN REWARDS", fill=(255, 255, 255))
    return img


def layar_iklan(dengan_x=False, cta=False):
    img = Image.new("RGB", (W, H), (15, 15, 25))
    d = ImageDraw.Draw(img)
    d.rectangle([40, 250, 500, 650], fill=(200, 60, 60))
    d.text((200, 430), "IKLAN", fill=(255, 255, 255))
    if cta:
        d.rounded_rectangle([120, 720, 420, 800], 18, fill=(40, 180, 80))
        d.text((215, 750), "DOWNLOAD", fill=(255, 255, 255))
    if dengan_x:
        cx, cy, r = W - 45, 45, 22
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(60, 60, 60))
        m = 11
        d.line([cx - m, cy - m, cx + m, cy + m], fill=(255, 255, 255), width=5)
        d.line([cx + m, cy - m, cx - m, cy + m], fill=(255, 255, 255), width=5)
    return img


def urutan():
    gambar = [layar_puzzle(), layar_iklan(), layar_iklan(),
              layar_iklan(dengan_x=True), layar_puzzle()]
    teks = ["level 12 puzzle iklan rewards", "iklan 10 detik", "iklan 5 detik",
            "iklan selesai", "level 12 puzzle"]
    return gambar, teks


def main():
    lolos = 0
    # 1. deteksi X
    det = deteksi_layar(layar_iklan(dengan_x=True), "iklan selesai")
    print(f"deteksi X: layar={det.layar} pos={det.x_pos} skor={det.x_skor:.3f}")
    assert det.layar == "iklan_x" and det.x_skor >= 0.55
    assert abs(det.x_pos[0] - (W - 45)) <= 8 and abs(det.x_pos[1] - 45) <= 8
    lolos += 1
    # 2. endcard CTA terdeteksi sebagai endcard (X tetap satu-satunya target)
    det = deteksi_layar(layar_iklan(dengan_x=True, cta=True), "download install")
    print(f"endcard: layar={det.layar} skor={det.x_skor:.3f}")
    assert det.layar == "endcard"
    lolos += 1
    # 3. parser instruksi Indonesia + gerbang tidak tertimpa
    r = parse_instruksi("main puzzle sampai level selesai, buka iklan rewards, "
                        "tunggu selesai, tutup X langsung cepat, ulangi 5 kali, "
                        "berhenti bila muncul tawaran beli, jangan download")
    print("rencana:", r.ringkas())
    assert r.ulangan == 5 and r.min_detik_iklan == 12.0
    assert "tawaran beli" in r.berhenti_bila and "download" in r.larangan_tambahan
    lolos += 1

    # 4. jalan penuh dummy + memori simpan (jam palsu: iklan 15 dtk)
    ketukan = []
    jam = [0.0]
    gambar, teks = urutan()
    sesi = SesiPerintah(SumberDummy(gambar, teks),
                        ketuk=lambda x, y: ketukan.append((x, y)),
                        nama_game="Puzzle Dummy",
                        jam=lambda: jam.__setitem__(0, jam[0] + 5) or jam[0])
    print(sesi.terima("main puzzle, buka iklan rewards, tunggu selesai, tutup X, ulangi 1 kali"))
    print(sesi.terima("mulai"))
    print("ketukan:", ketukan)
    assert len(ketukan) == 1 and abs(ketukan[0][0] - (W - 45)) <= 8
    print(sesi.terima("ingat cara ini"))
    assert sesi.memori.data["putaran_sukses"] == 1
    assert sesi.memori.posisi_x_dikenal() is not None
    lolos += 1

    # 5. putar ulang dari memori (tanpa LLM) + perbarui
    ketukan2, jam2 = [], [0.0]
    gambar, teks = urutan()
    sesi2 = SesiPerintah(SumberDummy(gambar, teks),
                         ketuk=lambda x, y: ketukan2.append((x, y)),
                         nama_game="Puzzle Dummy",
                         jam=lambda: jam2.__setitem__(0, jam2[0] + 5) or jam2[0])
    sesi2.terima("main puzzle, buka iklan rewards, ulangi 1 kali")
    hasil = sesi2.terima("mulai")
    print(hasil)
    assert "putar ulang memori" in hasil
    assert sesi2.memori.data["putaran_sukses"] == 2
    print(sesi2.terima("apa yang diingat"))
    lolos += 1

    # 6. lupakan
    print(sesi2.terima("lupakan game ini"))
    assert sesi2.memori.posisi_x_dikenal() is None
    lolos += 1
    print(f"\nSEMUA UJI DUMMY LOLOS: {lolos}/6")


if __name__ == "__main__":
    main()
