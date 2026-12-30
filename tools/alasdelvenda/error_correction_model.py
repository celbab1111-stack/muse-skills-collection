#!/usr/bin/env python3
"""Model koreksi kesalahan Alas del Vendaval dari data laga terverifikasi.
Menang: koin sisa <100, deploy >=7, klik tanpa berhenti, lawan Daya <=36%.
Kalah: koin sisa 254-546, berhenti 30dtk akhir, Pillbox belakang berlebih,
spam depan murni, lawan Daya >=39%, koordinat tetap meleset, klik look ambigu.
"""
def diagnose(koin_sisa, deploy, berhenti_akhir_dtk, daya_lawan, daya_kita=36):
    sebab, solusi = [], []
    if koin_sisa >= 100:
        sebab.append(f"koin menganggur {koin_sisa}")
        solusi.append("rotasi semua pin + lewati pin cooldown, interval klik turun")
    if deploy < 7:
        sebab.append(f"deploy hanya {deploy}")
        solusi.append("deteksi pin adaptif per frame, program sejak pencarian rival")
    if berhenti_akhir_dtk >= 10:
        sebab.append(f"berhenti deploy {berhenti_akhir_dtk}dtk sebelum timer habis")
        solusi.append("klik tanpa berhenti sampai timer 0 / layar hasil")
    if daya_lawan >= daya_kita + 3:
        sebab.append(f"Daya lawan {daya_lawan}% > kita {daya_kita}%")
        solusi.append("pertahanan ring dulu, maksimalkan deploy, terima risiko; naikkan Daya via upgrade shard")
    if not sebab:
        sebab.append("tidak ada kesalahan sistem; lawan/komposisi lebih kuat")
        solusi.append("naikkan Daya + unit Lv8, uji komposisi Tank depan Rocketeer belakang")
    return sebab, solusi

if __name__ == "__main__":
    for kasus in [(466,3,0,39),(42,7,0,31),(254,6,30,39)]:
        print(kasus, diagnose(*kasus))
# Final 22 Des 8 laga 2W-6L: Teknologi = panel 3 boost biaya 30->60, WAJIB klik kartu tengah.
# Optimal Teknologi tiap 15dtk maks 6 sejak dtk 8; rotasi 3 pin terdepan saja
# (semua pin & pin murah kalah); pin diam >3 klik lewati 6dtk; interval efektif frame 1,3-2dtk.
# Run malam 22-23 Des: Berlian 11->13 Daya 37% trofi 270 2W-4L.
# Ekonomi lawan deploy 31-34 vs kita 7-8 = kendala utama; Derrick pertama+berulang.
# Teknologi dtk30 maks4; area pin sekitar HQ; boost panel putih saja.
# 24 Des: Rekor Hari7 = Lampu Tank Shard x1 BUKAN unit baru, cap tetap 6.
# Pin heks relatif HQ offset +-77/+-38 & +-75 vertikal; ikon unit berputar tiap laga,
# Derrick slot6 biaya50 kenali ikon per laga. Centroid filter menempel garis wilayah.

# Koreksi 29 Des 2026 malam (2W-4L, Berlian 25->27, trofi 170->200):
# TERBUKTI: klik petak biaya unit di bawah HQ prioritas Derrick = deploy 15, Derrick 4, menang.
# Klik/seret pin di atas HQ = deploy 0-1, kalah. Teknologi tanpa panel boost = koin terbuang.
# Aturan otomatis tiap kekalahan: diagnosis akar -> ubah satu variabel -> uji laga berikut -> catat hasil.
METODE_DEPLOY = "petak_biaya_bawah_hq_derrick_first"
