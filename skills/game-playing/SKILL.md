---
name: game-playing
description: Play browser/Telegram games for the user end-to-end — login routing, movement/input that actually works per browser, long-session safety, free-reward chasing, hunger/night guards, and verified before-after reporting. Use for any game task (farming, daily quests, tutorial missions, claims), especially long sessions.
version: "1.0.0"
---

# game-playing — bermain game untuk user, sesi lama aman

Gabungan terapan: `long_running_browser_games` (sesi lama), `browser-automation`
(Playwright), `datacenter-ip-escape` + `vm-escape` (rute login/IP), ditambah
pelajaran terverifikasi SunCrown/Age of Shards/CapsGame/FEED/Gold Clicker.
Perintah user 13 Des 2026: gunakan semuanya, terutama untuk sesi lama.

## 1. Rute login dulu, jangan retry buta
- Diagnosis sebelum mencoba ulang: blokir IP datacenter (403/Turnstile gagal
  berulang) TIDAK diperbaiki stealth/fingerprint. Jalur keluar: API resmi →
  profil persisten VM (login sekali) → browser perangkat user (IP rumah) →
  proxy residensial. Lihat skill datacenter-ip-escape/vm-escape + alatnya.
- Login tersimpan Secure Vault dipakai browser task; password tidak pernah
  diekstrak ke skrip/chat/memory. Bot VM login sekali hanya dari env sesaat.
- Satu sesi live per akun. "Playing somewhere else" = sesi kedua hidup:
  temukan dan tutup, jangan ping-pong reconnect. Watchdog hanya mengamati,
  tidak pernah membuka sesi/login sendiri.

## 2. Input gerak: yang terbukti per jalur
- Browser cloud: batch ketukan WASD berhenti setelah ketukan pertama;
  click-to-move/joystick sering tidak ada. Cocok untuk klaim/klik UI saja.
- Browser perangkat: batch banyak ketukan WASD diterapkan semua (8–26 aksi);
  ikuti panah penunjuk misi, gather/serang lewat tombol attack di layar
  (Space saja belum tentu menaikkan counter). Jalur utama game gerak.
- Playwright VM: tahan tombol sungguhan `keyboard.down/up` + event
  keydown/keyup sintetis ke window (game umumnya melacak tombol via listener
  window, blur mengosongkan). Tahan mouse sering = swing/gather.
- Bedah bundle publik game bila macet: konfigurasi (kecepatan, hunger/detik,
  durasi siang/malam), teks tutorial, listener input. Jangan utak-atik state
  server/klien untuk curang; jangan solver CAPTCHA.

## 3. Penjaga sesi lama (wajib)
- Modelkan sumber daya yang habis saat online (hunger/energi/HP): hitung
  anggaran detik aman, berhenti SEBELUM batas tumbang dengan margin.
- Jangan lewati fase berbahaya tanpa pertahanan (malam SunCrown: tumbang +
  Gold dicuri −30; kematian Age of Shards mengurangi XP sejak Lv 10).
  Tutup tab = offline = pemulihan; sesi pendek berulang > sesi panjang nekat.
- Kerja per potongan pendek, verifikasi tiap klik penting; klik saat browser
  mati = status tidak diketahui, cek ulang keadaan, jangan asumsikan.
- Parkir aksi yang gagal identik 3x dengan penyebab terdiagnosis; coba lagi
  hanya bila keadaan berubah material. Laporkan hanya saat berubah.
- Cek saldo/kuota vs ambang aturan tetap sebelum bilang tidak ada yang bisa
  diklaim/dibeli.

## 4. Reward gratis & batas belanja
- Urutan kejar: login harian → daily quest selesai → tutorial → Pass tier
  gratis → misi berikutnya. Catat saldo sebelum–sesudah tiap klaim.
- Hanya gratis kecuali user menyetujui belanja spesifik: sebut item, biaya,
  saldo sebelum, efeknya; tunggu persetujuan persis itu. Tanpa connect
  wallet/sign/top-up/uang asli/Auto berbayar tanpa persetujuan terpisah.
- Popup berbayar ditolak ("Later"/tutup). Tawaran bind wallet dilewati.

## 5. Alat & jadwal
- Buat/oprek alat per game di `~/workspace/tools/<game>/`: profil persisten,
  mode check/login/daily/gather/watch/selftest, kunci satu sesi, riwayat
  JSONL, screenshot (fallback CDP), penjaga sumber daya, README.
- Cron per game: cek sesi live dulu, alat VM dulu, browser perangkat
  cadangan, lapor hanya bila reward/saldo berubah, misi selesai, atau
  terblokir. Berhenti hanya bila user bilang stop; Stop terbaru menang.
- Laporan jujur: selesai vs terblokir vs butuh user, angka sebelum–sesudah,
  biaya/kerugian sesi disebut apa adanya, penyebab hanya setelah terbukti.

## Catatan per game (terverifikasi)
- SunCrown: hunger 0,6/dtk + 0,5/dtk bergerak, siang 90 dtk malam 65 dtk,
  berhenti sebelum malam/hunger 20; alat `tools/suncrown/suncrown_bot.py`,
  cron `suncrown-daily-free` ~09:17 WIB, jalur perangkat utama.
  Pemulihan (konfigurasi publik): palem/semak drop food +14 (node 2 HP,
  respawn 110 dtk), Roast meat +22 hunger, Healing potion +45 HP, crate
  food +18; pohon wood 3, batu stone 3, tambang emas gold 3 + gold mine
  offline dikoleksi di rumah. Loop lancar: gather palem dulu untuk hunger,
  baru resource lain; bangun fence/rumah + gold mine untuk penghasilan
  offline; jangan farming saat HP/hunger kritis tanpa item pemulihan.
- Age of Shards: farming 24 jam, satu sesi, buff diperbarui + diverifikasi,
  jangan sesi ganda (penjaga cron dinonaktifkan karena itu).
- CapsGame/FEED/REAP/Gold Clicker: profil persisten VM + cron, klaim gratis
  saja, aksi terblokir diparkir (mis. Daily Login CapsGame via web).
