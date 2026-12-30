# CapsGame Telegram Tool

Daily Login claim CapsGame lewat Telegram Web Mini App, memakai login
tersimpan di profil persisten VM (perintah user 17 Des 2026: "Login
tersimpan saja" — tanpa QR/login baru, tanpa menyalin profil).

## Pakai

```bash
PY=~/workspace/tools/scrapling-venv/bin/python
$PY ~/workspace/tools/capsgame-telegram/capsgame_telegram_tool.py check
$PY ~/workspace/tools/capsgame-telegram/capsgame_telegram_tool.py diagnose
$PY ~/workspace/tools/capsgame-telegram/capsgame_telegram_tool.py claim            # antre profil s.d. 45 mnt
$PY ~/workspace/tools/capsgame-telegram/capsgame_telegram_tool.py claim --wait-free 600
```

Hasil: `RESULT_STATE ...` di stdout; screenshot + JSON di
`~/workspace/telegram-persistent-profile/runs/capsgame-tg-tool-*`.

## Pelajaran yang sudah dipasang di alat (17 Des 2026)

1. **Salah aplikasi**: tombol "Open" pertama di pencarian Telegram milik
   aplikasi Recent (Victors), bukan CapsGame. Alat menunggu "CapsGame"
   muncul, lalu mengklik Open hanya di dalam kontainer hasil CapsGame.
   Aplikasi terbuka yang URL-nya bukan capsgame = abort, nol klik.
2. **Klik JS tidak meluncurkan Mini App**: `element.click()` diam saja.
   Alat memakai klik mouse asli di tengah bounding box, dan verifikasi
   peluncuran dari URL iframe capsgame.
3. **Relay proxy basi per-domain**: play.capsgame.tg = 000 lewat
   127.0.0.1:8888 sementara web.telegram.org = 200; restart relay
   memperbaikinya (000 -> 200). Preflight alat mengecek dua domain itu
   dan me-restart relay sekali bila pola basi terdeteksi.

## Batas aman

- Hanya klik Claim Daily Login bila konteks Daily Login/Advent terlihat.
- Tidak pernah klik wallet/connect/pay/buy/deposit/break/PvP/Bet/
  Madness/sell/mint/trade/withdraw/Piggy.
- Klaim diverifikasi dari saldo $GUM sebelum/sesudah, bukan pop-up.
- Satu sesi: profil persisten hanya satu; `--wait-free` antre dan
  menyambar begitu profil bebas. Profil tidak disalin (auth key
  duplikat bisa mematikan sesi Telegram).

## Temuan uji live 17 Des 2026 malam

- Mini App CapsGame TERBUKA lewat Telegram Web (login tersimpan):
  SIGMA393, saldo 10.936 $GUM. Panel Daily Login TIDAK muncul di Home
  maupun tab Quests pukul 23:29–23:43 WIB (sebelum reset ~07:00).
  Di Quests terlihat milestone 500/1.000 Claimed, tombol Claim
  1.500/2.000/x1 tampil tapi tidak diklik (berisiko silent no-op,
  bukan Daily Login).
- Tab Quests CRASH di headless shell (2x reproduksi persis sesudah
  klik Quests). WAJIB mode headed xvfb:
  `CAPSGAME_HEADED=1 xvfb-run -a -s "-screen 0 1280x900x24" python capsgame_telegram_tool.py claim`
- Pencarian Telegram kadang tidak memuat hasil CapsGame; alat retry
  pencarian + reload 3x.
- Teks "daily $GUM reward" (Boss) bukan Daily Login; deteksi alat
  kini frasa ketat + tombol harus terlihat di layar Mini App.
- Berikutnya: jalankan claim tepat sesudah reset ~07:05 WIB, saat
  panel Daily Login paling mungkin muncul pertama kali.
- Uji klaim 17 Des 23:51–18 Des 00:01 WIB (perintah user "Coba duanya"):
  milestone Claim 1.500/2.000/pack x1 diklik, saldo tetap 10.936 =
  silent no-op terkonfirmasi. Claim tutorial +5K / level 5 +25K ada di
  DOM tapi tidak pernah tampil terlihat di tab Daily/Weekly/Global
  sesudah digulir semua (Global semua Done kecuali Play PvP 2/5 Start,
  dilarang) — kemungkinan panel onboarding tersembunyi/sudah terklaim.
  Mode `claims` di alat mengulang uji ini.

## Mode `work` (18 Des 2026)

Urutan: Pocket (ikon coin kiri Play -> sheet Piggy Bank -> Collect
hanya bila konteks +300 terlihat) -> Daily Login ketat -> Tower 2.0
level target di kode (klik kartu Level/Continue, Start the battle,
battle loop DOM HP/ATK: tempatkan tangan ke slot depan/belakang,
serang musuh HP terendah, End round; kalah = Try again/Go home,
menang = Go to the next level) -> sensus caps/collections untuk
korban duplikat Common.

Pelajaran live 18 Des:
- `profile_busy()` lama false-positive (pgrep mencocokkan shell agen
  lain yang menyebut path profil) -> kini hanya proses Chromium asli.
- Battle Tower persisten di server: masuk Tower lagi melanjutkan
  battle yang sama (kartu "Continue").
- Tower Lv 25 kalah 2x di VM (sebelum Susuwatari Rare+ efektif),
  lalu menang di cloud +5.800. Lv 26 kalah 1x di VM (musuh
  14/16/20 ATK, deck Common 6-9 mati satu pukulan), energi habis
  (3/30) sehingga percobaan ke-2 tidak dimainkan.
- Pocket VM terklaim +300 terverifikasi 1.576 -> 1.876.
- Collections Honey Pot/Rocker Mice/Puppet Street/Kapuzya tidak
  punya Common x>=2 (semua Common x1, sisanya Common+/Rare), jadi
  upgrade Common->Common+ korban se-desain tidak dikerjakan;
  quest Upgrade a cap tetap 1/3, poin 20, milestone 1.000 belum
  claimable. Saldo akhir sesi 8.276 $GUM, Iron 9.412 #1055.
