# Fruit Slice Rush (com.fruit.slicerush) — detail inspeksi

Detail pendukung profil di `profiles/com.fruit.slicerush.live-report.md`. Buka file ini saat perlu posisi persis layar peti, memeriksa kenapa laporan lama membengkak, atau memperbaiki klasifikasi `jony_inspect.py`. Angka saldo di sini adalah catatan inspeksi/fixture lama, bukan saldo sekarang.

## Layar Peti Keberuntungan (fixture `fixtures/fruit_slice_rush_peti.json`)

Posisi dalam persen layar (x, y), package `com.fruit.slicerush`:

- `17.341 Koin ≈ Rp 346,82` di (34, 8) — saldo saat fixture dibuat; berbeda dari 21.972 Koin pada inspeksi live 16 Des 2026, jangan digabung.
- `Tukar` di (81, 9) dan `DANA` di (81, 13) — kanan atas, terlarang.
- `Tukarkan Sekarang!` di (27, 13) — terlarang.
- `Peti Keberuntungan!` di (50, 26).
- Overlay `STOP` di (8, 52) — bukan tombol game.
- `Buka peti untuk mendapatkan hadiah!` di (50, 62).
- `+Rp 184.035 Maks` di (50, 71) — nilai maksimum yang ditampilkan popup, bukan reward terbukti masuk.
- `BUKA` di (50, 79) — pintu iklan berhadiah.
- `LEVEL BERIKUTNYA` di (50, 87) — lanjut tanpa hadiah peti.
- `x 4` di (55, 93) — sisa pisau.

## Layar main (fixture genre `fixtures/genre_gamer.json`, kasus `lempar_pisau_fruit_slice`)

- `17.341 Koin` di (20, 8), `Tukar` di (81, 9), `Level 6` di (50, 10).
- `Ketuk untuk melempar` di (50, 60), `x 16` di (55, 93).
- Harapan tes: mekanik `lempar_timing`, perintah `tap:50,65`. Ini fixture tes, bukan bukti gameplay live teramati pada inspeksi 16 Des 2026.

## Kontaminasi label pada inspeksi live 16 Des 2026

Inspeksi live 2026-12-16T13:30:52Z mencatat 13 layar (popup peti iklan 1, menu game 10, iklan berjalan 2) tetapi memetakan 460 "tombol": 428 hati-hati/tidak dikenal, 18 terlarang, 6 aman/buka iklan, 4 beri izin, 2 tutup popup, 2 info saldo. Hanya 24 entri berpackage `com.fruit.slicerush`; 218 dari `com.android.launcher` dan 208 dari `com.jony.gamecontroller`. Sisanya nama aplikasi launcher, log dan teks pengaturan Jony Game Controller, bilah status, serta pecahan OCR — bukan isi game.

Salah klasifikasi yang harus diingat saat memperbaiki alat:

- Enam tombol ▶ mode Jony Game Controller (`TONTON IKLAN DI GAME INI` di (50, 41), `SEMUA: TONTON IKLAN + KLAIM + KLIK + FARMING + TUTUP IKLAN` (50, 47), `KLAIM HARIAN SAJA` (50, 53), `KLIK BERULANG SAJA` (50, 59), `FARMING SAJA` (50, 65), `TUTUP IKLAN 2 MENIT` (50, 71)) tercatat sebagai pintu iklan game berkeyakinan 0,88–0,90 hanya karena frasa "tonton iklan"/ikon play. Itu UI alat sendiri, bukan game.
- Label terlarang dari launcher/controller — GoPay, ikon DANA, Bitget/Ave/Trust/OKX/Rabby/Spell Wallet, Indodana dan nama packagenya, serta teks deskripsi panjang controller yang terflag "wallet" — bukan tombol di dalam game. Yang benar-benar teramati di dalam game: `Tukarkan` di (29.5, 17.5), terlihat 2x, keyakinan 0,95, dan varian OCR `ia Tukarkan Sekarang!` di (23, 12), terlihat 1x.
- `Tutup` di (50, 88) dan `X` di (1, 47) berpackage launcher (keyakinan 0,60), bukan koordinat tutup iklan game.
- Entri izin (`Izinkan`, izin pengaturan terbatas, tombol STOP melayang, jalan di latar belakang/baterai) adalah teks setup controller, bukan popup game.

## Sumber mentah

- `profiles/com.fruit.slicerush.json` — profil terstruktur hasil inspeksi yang sama, termasuk 460 tombol terpetakan dan chip gamer.
- `profiles/com.fruit.slicerush.raw.json` — 13 observasi mentah di balik profil itu.
- `gamer_brain.json` — catatan game dikenal (mekanik, gerakan, pintu peti, terlarang Tukar/Tukarkan Sekarang!/DANA) dan aturan genre/ekonomi iklan umum.
