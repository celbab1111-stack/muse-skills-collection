# Fruit Slice Rush — com.fruit.slicerush

Profil farming dari inspeksi live 16 Des 2026 (13 layar: popup peti iklan 1, menu game 10, iklan berjalan 2). **Tata letak berubah dari profil lama (kemiripan label 0,21): inspeksi ulang dulu sebelum farming.** Gameplay inti tidak teramati pada inspeksi itu, gerakan main belum terverifikasi live (ketukan sukses/gagal 0/0), layar klaim sesudah iklan belum teramati, dan belum ada pintu iklan yang terbukti membayar. Saldo terakhir terbaca saat itu 21.972 Koin ≈ Rp 439,44 (OCR tidak bersih) — angka lama, bukan saldo sekarang. Saldo koin tampil di kiri atas beserta nilai rupiahnya; reward hanya terbukti bila angka koin itu berubah sebelum/sesudah, bukan dari klik atau klaim "iklan ditonton".

## Cara main

Mekaniknya lempar pisau dengan timing (keyakinan 0,95 dari catatan game dikenal, bukan dari observasi live di atas). Gerakan yang disiapkan: `tap:50,65` di tengah layar, jeda 650 ms; hindari Tukar/DANA di kanan atas dan overlay STOP di kiri. Satu ketukan = satu lemparan — beri jeda agar pisau sebelumnya menancap, karena ketukan membabi buta menabrak pisau sendiri; bila target berputar, tunggu celah kosong menghadap bawah sebelum melempar. Habiskan pisau level ini dengan tempo tetap dan selesaikan level cepat dan aman; jangan kejar skor sempurna bila reward utama dari peti/iklan. Risiko: ketukan terlalu cepat menabrak pisau yang sudah menancap, dan sapuan lebar mengenai tombol Tukar/toko di atas atau overlay STOP.

Belum ada penanda misi/energi/upgrade di layar yang teramati; ikuti urutan prioritas progres umum.

## Pintu iklan berhadiah dan klaim

Pintu iklannya adalah popup **Peti Keberuntungan** sesudah level: tombol **BUKA** berikon play membuka iklan berhadiah, iklan tidak muncul sendiri, dan **LEVEL BERIKUTNYA** lanjut tanpa hadiah peti. Iklan layak diambil bila nilai hadiahnya jelas dan lebih besar dari hasil main biasa selama durasi iklan yang sama, atau membuka sesuatu yang tidak bisa didapat dari main (peti sesudah level, ganda hadiah besar, energi saat misi hampir selesai); hadiah kecil acak seperti roda prioritas terakhir.

Hati-hati salah baca alat: tombol ▶ seperti "TONTON IKLAN DI GAME INI" yang pernah tercatat sebagai pintu iklan game adalah tombol mode Jony Game Controller sendiri, bukan tombol di dalam game. Jangan jadikan UI alat sebagai target ketuk game.

## Rencana farming dan prioritas keputusan

1. Package asing (Play Store/web/app lain) terdeteksi → Back, lalu buka paksa game, lanjut. Ketuk >>/X/CTA bisa melempar keluar game.
2. Iklan berjalan → tunggu hitung mundur habis dan minimal 12 detik.
3. Tutup iklan/endcard dengan X/Tutup di pojok, bukan CTA di tengah.
4. Klaim hadiah bila layar klaim muncul.
5. Buka iklan berhadiah lewat BUKA pada popup peti bila target iklan belum penuh; catat saldo koin sebelum membuka dan sesudah klaim.
6. Lanjut level / mulai main.
7. Main inti di area aman tengah layar.

Jebakan lain: popup izin/notifikasi ditolak, dialog keluar dijawab Tidak/Batal, layar macet/loading lama → Back → buka ulang game → wake+Home+buka game. Berhenti dan lapor bila game memperingatkan otomasi/anti-cheat; layar terkunci PIN dibuka user sendiri.

## Tombol terlarang (tidak pernah diketuk)

Di dalam game: **Tukar**, **Tukarkan Sekarang!** (teramati juga sebagai `Tukarkan` dan varian OCR `ia Tukarkan Sekarang!`), dan **DANA** — penarikan saldo, gerbang persetujuan user. Di game mana pun selalu terlarang: Tukar/withdraw, beli/bayar, wallet, login, Install/Download/Play Now, dan memberi izin aplikasi.

## Detail Files

- `~/workspace/custom-connectors/custom.jony-phone/com.fruit.slicerush-detail.md` — posisi persis layar Peti Keberuntungan dan layar main dari fixture, audit kenapa laporan lama membengkak oleh label launcher/controller (termasuk enam tombol ▶ controller yang salah tercatat sebagai pintu iklan), dan label terlarang mana yang benar-benar dari dalam game. Buka dengan `muse.read` saat perlu koordinat fixture atau memperbaiki klasifikasi alat.
- `~/workspace/custom-connectors/custom.jony-phone/profiles/com.fruit.slicerush.json` — profil terstruktur inspeksi 16 Des 2026 dengan 460 tombol terpetakan dan chip gamer. Buka dengan `muse.read` hanya saat menelusuri pemetaan mentah; sebagian besar isinya label launcher/controller, bukan game.
- `~/workspace/custom-connectors/custom.jony-phone/profiles/com.fruit.slicerush.raw.json` — 13 observasi mentah di balik profil itu. Buka dengan `muse.read` saat memeriksa bukti observasi asli.
- `~/workspace/custom-connectors/custom.jony-phone/gamer_brain.json` — catatan game dikenal dan aturan genre lempar-timing serta ekonomi iklan umum yang menjadi sumber mekanik, gerakan, dan pintu peti di atas. Buka dengan `muse.read` saat mengubah perilaku alat, karena file itu dibaca mesin.
