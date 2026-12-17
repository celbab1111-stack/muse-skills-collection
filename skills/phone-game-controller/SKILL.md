---
name: phone-game-controller
description: Kontrol layar HP Android user dari VM via ADB/Wireless debugging+Tailscale untuk tugas game otomatis — screenshot, dump UI, tap teks/gambar, swipe, tutup iklan, runner tugas JSON dengan pengaman tombol berisiko. Pakai saat user minta mengendalikan HP, menjalankan tugas game di HP, klik otomatis di HP, atau pairing ADB.
---

# Phone Game Controller

Alat: `~/workspace/tools/phone-game-controller/phone_game.py`
Panduan lengkap: `~/workspace/tools/phone-game-controller/README.md`
Pendahulu: `~/workspace/apk-baru/phone-auto/` + APK Penutup Iklan.

## Alur wajib
1. `python3 ~/workspace/tools/phone-game-controller/phone_game.py doctor`
   — bila HP tidak terhubung, jangan mengarang keadaan layar. Minta user
   mengaktifkan Debugging nirkabel di HP dan mengirim IP:port pemasangan
   + kode 6 digit + IP:port koneksi (port berbeda). Kode pairing sekali
   pakai: jangan simpan di chat lanjutan/memory/file/log.
2. `pair` lalu `connect`; alamat tersimpan di config alat, berikutnya
   `reconnect`. Port berubah setelah HP restart/debugging mati =
   pairing ulang. Belum terbukti ADB menerima alamat Tailscale
   (100.74.181.42); bila connect gagal padahal data benar, laporkan
   apa adanya dan siapkan cadangan penerus TCP, jangan loop retry.
3. Uji pertama ke HP asli selalu urut: `status` → `shot` (lihat sendiri
   screenshot-nya) → `dump` → satu tap aman yang terlihat hasilnya.
   Selftest VM bukan bukti jalan di HP.
4. Tugas game: tulis file JSON di `tasks/`, `validate`, `--dry-run run`,
   baru run sungguhan. Screenshot bukti sebelum/sesudah untuk klaim
   reward; klik bukan bukti reward masuk.
5. Berhenti: `phone_game.py stop` (file STOP) atau Ctrl+C.

## Pengaman
- Tombol beli/bayar/wallet/deposit/withdraw/sign/approve/install/
  download ditolak alat; `--allow-risky`/`allow_risky` hanya untuk aksi
  spesifik yang disetujui eksplisit user. Uang asli/wallet/login/submit
  tetap gerbang persetujuan terpisah.
- Layar terkunci PIN/biometrik dibuka user. Penutup iklan tidak mengetuk
  CTA. Anti-cheat game bisa menghukum otomasi: kecepatan manusiawi,
  berhenti bila diperingatkan.
- Satu HP satu sesi kendali; jangan jalankan dua runner bersamaan.

## Jony Game Controller v3 + connector live (16 Des 2026)
APK `~/workspace/apk-baru/jony-game-controller/Jony-Game-Controller.apk`
v3.0 (8,4 MB): OCR Tesseract 5 Indonesia+Inggris offline di HP, otak
klasifikasi layar live (menu/main/iklan/endcard/klaim/toko/dialog
keluar/loading/login), penglihatan gerak video, pembelajaran posisi
tombol per game, mesin tugas komplit amati->putuskan->bertindak->
verifikasi. TANPA debugging nirkabel/pairing ADB sama sekali.
Connector live ber-token port 8765 lewat Tailscale: doc + klien di
`~/workspace/custom-connectors/custom.jony-phone/` (CONNECTOR.md,
jony_phone.py). Token dari aplikasi HP, jangan simpan di memory/file.

## v3.1–v4.1 + loop otak Muse (16 Des 2026 malam)
- v3.1: saring teks status melayang alat sendiri dari pencari tombol
  (bug terbukti: OCR membaca kata "iklan" di status lalu mengetuk STOP
  sendiri; saldo Fruit Slice Rush tetap 1.844, reward 0).
- v3.2: `wake` nyalakan layar mati + bangun otomatis sebelum
  open/start/tap/swipe; layar dijaga menyala selama tugas.
- v3.3: Remote Console `/console` model remote-debugging browser.
- v4.0: kendali penuh (lock/recents/notifications/quicksettings/power,
  doubletap/longpress/drag/pinch/scroll, type+enter, volume, clipboard,
  /apps, /device, /shot.jpg).
- Loop pengawas otak Muse: lihat layar live -> putuskan -> bertindak
  ~1 dtk tanpa menunggu chat; layar macet ~8 putaran masuk tangga
  pemulihan; connector putus reconnect sendiri. Bug kode = Jony perbaiki
  + build versi baru; user hanya install update, nyalakan Aksesibilitas,
  buka kunci PIN/biometrik.
- ATURAN TETAP v4.1 (perintah user 16 Des 19:32 WIB): ketuk >>/X yang
  malah membuka link/download/Play Store/web = paket asing terdeteksi ->
  Back buang jendelanya -> buka paksa game kembali -> lanjut main +
  farming iklan, tanpa berhenti/menunggu user. Berlaku di mesin HP
  (termasuk saat menunggu iklan) DAN loop otak Muse. Paket game sendiri
  dan paket iklan jangan salah dibuang. v4.1 dikirim 19:33 WIB, menunggu
  install di HP + uji live (bukti kembali dari Play Store/web + saldo
  sebelum/sesudah; reward hanya dari saldo berubah).

## Inspeksi mendalam sebelum farming game baru (16 Des 2026 20:22 WIB)
User memerintahkan alat analisis mendalam agar cepat paham cara bermain
setiap game yang akan dimainkan. Alat: `jony_inspect.py` di folder
connector jony-phone (sisi VM, endpoint yang sudah ada, tanpa ubah APK).
Alur wajib game baru: (1) inspeksi PASIF dulu `--samples 8 --shots ...`
— peta tombol aman/terlarang + loop permainan + profil
`profiles/<package>.json`; (2) baca bagian belum-terverifikasi;
(3) `--probe-safe` untuk uji ketuk kandidat aman saja, terverifikasi
perubahan layar; (4) baru farming memakai profil + `decide_next`.
Klasifikasi memakai konteks layar, bukan kata kunci tunggal: BUKA hanya
pintu iklan berhadiah bila ada konteks peti/hadiah (Fruit Slice Rush:
Peti Keberuntungan; iklan tidak muncul sendiri), LEVEL BERIKUTNYA =
lanjut, Tukar/DANA/withdraw/beli/wallet/login/Install/Play Now selalu
terlarang dan diperiksa sebelum peran aman. Tes 16/16:
`python3 -m unittest test_jony_inspect` di folder connector.
Pelengkap antisipasi 20:24 WIB: perpustakaan pola layar umum (menu,
gameplay ketuk/sapuan/lempar, popup peti/hadiah, pintu iklan frasa
ID/EN + ikon play, iklan berjalan/endcard, klaim, lanjut level, toko,
dialog keluar, dinding login, package asing, memuat/macet, popup
izin) di `fixtures/pola_layar_umum.json`; tiap kesimpulan berkeyakinan
+ bukti, `decide_next` memilih `amati_lagi` di bawah ambang
(layar <0,50, tombol <0,75) dan tidak pernah menebak tombol berisiko;
pembelajaran ketukan sukses/gagal per package+layar masuk profil
(2x gagal -> hati-hati), profil lama digabung bawaan, tata letak
berubah (kemiripan label <0,5) ditandai `perlu_inspeksi_ulang`;
laporan user berisi cara main/pintu iklan/klaim/terlarang/jebakan/
rencana farming + JSON mentah `profiles/<package>.raw.json`.
Tes 26/26 offline; pola baru belum teruji live di HP.

## Chip otak skills gamer (16 Des 2026 20:28 WIB)
Pengetahuan bermain game ditanam ke alat: `gamer_brain.json` +
`gamer_brain.py` di folder connector jony-phone, skill pendamping
`gamer-brain`. Isi: 14 genre/mekanik + gerakan tepatnya (lempar pisau
= ketuk tengah `tap:50,65`, bukan sapuan), strategi progres, ekonomi
iklan berhadiah (prioritas pintu peti>ganda>harian>tonton>hidup
kedua>roda), risiko, pembelajaran adaptif per game (interval, pintu
terbukti membayar dari saldo). Profil inspeksi membawa `chip_gamer`;
`decide_next` mendahulukan pintu iklan bernilai tinggi sebelum klaim
dan mengusulkan gerakan mekanik; loop otak `jony_brain.py` memakai
`decide_action` (inspeksi + chip) + memuat profil. Tes 37/37 offline
(`test_jony_inspect` + `test_gamer_brain`); gerakan genre baru belum
teruji live di HP.
