# SunCrown tools

- `suncrown_doctor.py` — diagnosa egress/rute login (VM datacenter vs perangkat vs proxy HP vs QuanticData), fail-closed.
- `suncrown_bot.py` — bot Playwright VM profil persisten `~/workspace/suncrown-persistent-profile/`:
  - `selftest` uji offline parser HUD + model hunger (teruji 13 Des 2026 02:52 WIB, SELFTEST_OK).
  - `check` buka game, baca teks DOM + screenshot (fallback CDP bila screenshot biasa timeout di swiftshader); teruji 02:51 WIB: halaman login + banner Hayoloh terbaca.
  - `login` login email sekali ke profil (kredensial hanya dari env `SUNCROWN_EMAIL`/`SUNCROWN_PASSWORD`, tidak disimpan); sesudah itu sesi persisten. Password Secure Vault tidak bisa diekstrak ke skrip — disengaja.
  - `gather --seconds N` tahan WASD diagonal sungguhan dua jalur (keyboard Playwright + event keydown sintetis ke window; game melacak tombol via listener window keydown/keyup, blur mengosongkan — dari bundle publik game) rute diagonal d+s dulu lalu sapuan mata angin; gather bergantian tahan Space dan tahan mouse (tutorial game: Space atau tahan mouse). Penjaga hunger berhenti di <=20/100.
  - `watch --sessions N --recover-min M` sesi gather berulang: berhenti saat hunger rendah, tutup tab (hunger pulih offline), tunggu M menit, masuk lagi, sampai Gather 5/5 lalu klaim daily.
  - `daily` klik klaim gratis Claim/Collect/Got it saja; `all` login -> daily -> gather.
  - Pengaman: kunci satu sesi `.bot.lock`, riwayat `history.jsonl`, model hunger 0,6/dtk + 0,5/dtk bergerak (konfigurasi publik game; siang 90 dtk, malam 65 dtk, kecepatan hero 8,64).
- Chromium: alat otomatis memakai Chromium terpasang terbaru di `~/.cache/ms-playwright`.
- Proxy: `EGRESS_PROXY` atau relay VM `http://127.0.0.1:8888`.
- Batas: tanpa connect wallet/sign/bayar/Auto battle berbayar/belanja premium; checkbox Cloudflare diklik sekali, gagal = berhenti lapor (bukan solver CAPTCHA); state game tidak diutak-atik.
- `plan --state-json '{...}'` mesin strategi: keadaan -> urutan aksi (klaim, outpost via perangkat, miner/gold mine/storehouse, dinding tanpa Gems, cadangan Gold, siklus aman).
- `auto --minutes 210` supervisor sesi panjang minimal 3,5 jam: siklus klaim+gather+pulih offline, disconnect dibuka ulang, plan tiap siklus, tidak berhenti di tengah.
- Rute gerak `route_keys(bearing)` 8 arah WASD diagonal; tahan tombol 3 jalur di gather.
- Terpasang di sesi terjadwal SunCrown (plan dulu, auto bila profil VM login, cloud/perangkat cadangan).

## proxy_login.py (17 Des 2026)
Proxy residensial QuanticData trial 100MB (kedaluwarsa 20 Des 02:07 WIB) untuk login/farming dari VM: relay lokal 127.0.0.1:8899, allowlist domain game+Cloudflare, blokir image/media/font, hitung byte + quota.json, fail-closed sisa <5MB. Kredensial dibaca dari .quanticdata-lines.json (format user:pass@host:port) / env QD_PROXY_URL, tidak dicetak. `check` teruji: IP keluar residensial ID, 0,004MB. `login` teruji membuka SunCrown tanpa Turnstile, ±5MB; login akun hanya bila SUNCROWN_EMAIL/SUNCROWN_PASSWORD diberikan sesaat via env. `serve` untuk suncrown_bot EGRESS_PROXY=http://127.0.0.1:8899.

## Percepatan main (18 Des 2026, pola Age of Shards)
Ditambah ke `suncrown_bot.py` (bukan file baru):
- `plan --state-json '{...}'` kini juga `palace_plan`: tabel biaya Palace I-IV terverifikasi, kekurangan bahan, ETA jam per sumber dari laju terukur (Wood ~500/jam, Stone ~470/jam, Gems ~6,5/jam), bottleneck, urutan aksi tercepat. Uji Lv23 Wood283/Stone466/Gold44,3K/Gems49 -> Palace IV kurang Wood5.417/Stone4.379/Gems8, ETA ~10,8 jam, bottleneck Wood.
- `interval --state-json '{...}'` catat saldo ke `intervals.jsonl` + hitung laju/jam vs catatan sebelumnya.
- `supervise --state-json '{"event":"turnstile|tab_closed|disconnect|playing_elsewhere","cloud":"cloud1","elapsed_min":N,"total_min":600}'` mesin keputusan supervisor cloud: Turnstile/tab tertutup -> pindah cloud satunya lanjut sisa durasi; playing_elsewhere -> stop+lapor (anti ping-pong sesi ganda). Kunci satu sesi tetap `.bot.lock`.
- selftest mencakup ketiganya. Estimasi percepatan: keputusan upgrade di titik cukup (tanpa jeda antar-sesi) + anti-putus Turnstile menghemat ~2-7 jam hilang per hari pola 2x10 jam.

## v2 2x + anti macet/putus (20 Des 2026)
- `plan2 --state-json '{...}'`: plan ter-cache + batch aksi (klaim/miner/repair/upgrade) 1 panggilan.
- `benchmark`: ukur v1 vs v2 (hasil 20 Des: ~42-50us vs ~13-14us = 3,25-3,56x jalur keputusan).
- Watchdog: macet bila Day+saldo tak berubah >=10 menit -> pemulihan berjenjang refresh_tab -> buka_ulang -> pindah_cloud -> proxy_login (proxy hanya login), backoff 15-300dtk, heartbeat 60dtk, playing_elsewhere stop.
- Log interval tail-read O(1). Laju game sendiri tetap bottleneck Wood ~500/jam (miner) — alat tidak mengubah laju game.

## v3 — 6 gerakan 1 panggilan (20 Des 2026)
`python3 suncrown_bot.py plan3 --state-json '{"level":23,"wood":4242,"stone":3919,"gold":52500,"gems":108,"day":358,"minute":562,"wall_pct":100,"miners":11,"cap":11,"night":0,"claim_ready":1,"boss_mission":1,"event":0,"attempt":0}'`
Keputusan 6 gerakan sekaligus: 1 miner kirim/recall, 2 klaim tepat reset
07:00 WIB, 3 urutan upgrade Palace>forge>barracks>storehouse>gold mine,
4 repair sebelum malam boss, 5 outpost/night boss, 6 hire miner — plus
aksi supervisor anti-macet. 128 template keputusan diprecompute; hasil
tuple immutable. Benchmark: `python3 suncrown_bot.py benchmark`
(v3 vs v2, keadaan sama + keadaan berubah).

## Stabilizer ping (20 Des 2026)
`python3 suncrown_bot.py ping --samples 5 --interval-s 2` — ukur DNS+TCP+TLS ke suncrown.tapegame.org tanpa login/kredensial, log `ping.jsonl`, hitung median/jitter/lonjakan/putus, keputusan adaptif: lanjut / jeda ringan / jeda aksi / retry backoff / pindah cloud (putus beruntun >=3). Ambang: normal <=300ms, lambat >800ms, buruk >2000ms.
