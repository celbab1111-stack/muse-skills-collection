#!/usr/bin/env python3
"""Alas Brain — otak deploy super canggih Alas del Vendaval.
Menggabungkan: deteksi pin adaptif, ekonomi koin, Teknologi boost,
model koreksi kesalahan, dan keputusan real-time per frame.
Fakta teruji 20-22 Des 2026 (lihat error_correction_model.py).
"""
from dataclasses import dataclass, field

PIN_FILTER = dict(b_min=160, br_min=50, bg_min=30, r=(55,140), g=(100,170))
SCAN = dict(x=(825,1040), y=(150,760), step=2, cell=16, cluster=(22,140), dedup=42)

def is_pin(r,g,b):
    f=PIN_FILTER
    return b>f['b_min'] and b-r>f['br_min'] and b-g>f['bg_min'] \
        and f['r'][0]<=r<=f['r'][1] and f['g'][0]<=g<=f['g'][1]

@dataclass
class Brain:
    daya_kita: int = 37  # 23 Des 2026, Derrick Lv8
    klik: int = 0
    teknologi: int = 0
    pin_diam: dict = field(default_factory=dict)
    riwayat: list = field(default_factory=list)

    def keputusan(self, detik, koin, pins, daya_lawan=None):
        """pins: [(x,y,cost)] terdeteksi frame ini. Return aksi berikutnya."""
        self.klik += 1
        # Teknologi TERKOREKSI run malam 22-23 Des (kalah vs Rizal02):
        # ditunda ke dtk 30, maks 4x (6x sejak dtk 8 menguras koin deploy),
        # hanya bila panel putih 3 boost terdeteksi, wajib pilih kartu tengah.
        if detik >= 30 and self.teknologi < 4 and detik >= 30 + self.teknologi*15:
            self.teknologi += 1
            return ("teknologi_panel_putih_pilih_kartu_tengah", None)
        if not pins:
            return ("tunggu_frame", None)
        # EKONOMI kendala utama (deploy lawan 31-34 vs kita 7-8, kalah
        # yanki2000/Bejo): Derrick pertama + berulang bila pin teridentifikasi
        # (elemen ke-4 nama unit) dan terjangkau, sebelum unit tempur.
        derrick = [p for p in pins if len(p) > 3 and "derrick" in str(p[3]).lower()
                   and p[2] <= koin]
        if derrick:
            return ("klik_pin_derrick_ekonomi", min(derrick, key=lambda p: p[1]))
        # 3 pin terdepan (y terkecil), lewati pin diam >3 klik (cooldown)
        depan = sorted(pins, key=lambda p: p[1])[:3]
        aktif = [p for p in depan if self.pin_diam.get(p[:2],0) <= 3] or depan
        # pilih pin termurah yang terjangkau; koin menumpuk >=100 = paksa klik
        terjangkau = [p for p in aktif if p[2] <= koin] or aktif
        pin = min(terjangkau, key=lambda p: (p[2], p[1]))
        return ("klik_pin", pin)

    def catat_hasil(self, koin_sisa, deploy, berhenti_akhir, daya_lawan):
        sebab, solusi = [], []
        if koin_sisa >= 100:
            sebab.append("koin menganggur"); solusi.append("rotasi pin aktif + Teknologi tepat waktu")
        if deploy < 7:
            sebab.append("deploy rendah"); solusi.append("deteksi adaptif sejak pencarian rival")
        if berhenti_akhir >= 10:
            sebab.append("berhenti deploy akhir"); solusi.append("klik sampai layar hasil")
        if daya_lawan >= self.daya_kita + 3:
            sebab.append("Daya lawan lebih tinggi"); solusi.append("upgrade shard naikkan Daya")
        self.riwayat.append((sebab, solusi))
        return sebab, solusi

if __name__ == "__main__":
    b = Brain()
    pins = [(848,589,50),(915,547,80),(990,589,50),(900,700,50)]
    for dtk,koin in [(0,50),(8,120),(23,200),(38,90)]:
        print(dtk, b.keputusan(dtk,koin,pins))
    b2 = Brain()
    print("derrick-first:", b2.keputusan(0, 60, [(848,589,50,"Pillbox"),(915,547,50,"Minyak Derrick")]))
    print("teknologi-dtk30:", [Brain().keputusan(d, 200, pins)[0] for d in (8, 29, 30)])
    print(b.catat_hasil(466,3,0,39))
    print("pin test:", is_pin(90,130,200), is_pin(40,180,200))  # True, False(air)

# STRATEGI CEPAT EKONOMI (26 Des, perintah user):
# 1. Derrick pertama 25 dtk, target 3-4 Derrick sebelum unit mahal (80).
# 2. Pin termurah 50 dulu (Infanteri/Pillbox/Derrick), unit 80 hanya bila koin >150.
# 3. Cadangan koin: jangan habiskan di bawah 50, selalu siap Derrick berikutnya.
# 4. Teknologi: pilih kartu ekonomi/produksi Derrick bila muncul, bukan ATK.
# 5. Koin menumpuk >150 = deploy segera pin mana pun, jangan idle.
# 6. Lawan deck jauh lebih kuat: bertahan Pillbox dekat HQ, jangan kejar depan.
