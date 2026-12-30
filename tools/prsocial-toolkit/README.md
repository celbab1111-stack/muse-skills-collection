# prsocial-toolkit — perlengkapan mengatasi segala masalah pr.social

Toolkit terpadu di VM yang menggabungkan alat yang sudah terbukti dan
menambah pemeriksa kesehatan + pencatat masalah/solusi. Cloud browser
bawaan tidak bisa dipasangi software custom di dalamnya; toolkit ini
mengendalikan dari luar supaya tidak ada tugas yang terlewat.

## Satu perintah status

```bash
python3 ~/workspace/tools/prsocial-toolkit/toolkit.py
```

Menampilkan ringkasan Bahasa Indonesia: saldo terakhir, My Tasks
(All/Paid/On review/Rejected), cooldown Instagram, slot habis tercatat,
kesehatan semua alat, dan pengingat run otomatis tiap 2 jam di cloud
(Premium > TikTok > Instagram > X > Telegram).

## Perintah lain

| Perintah | Fungsi |
|---|---|
| `toolkit.py health` | Pemeriksa kesehatan: relay VM hidup + tembus internet, profil Telegram ada/bebas, prsocial-fast, template cloud, alat bukti, cooldown Instagram |
| `toolkit.py fix-relay` | Nyalakan ulang relay VM 127.0.0.1:8888 bila mati, verifikasi port + HTTP 200 |
| `toolkit.py masalah` | Daftar masalah dikenal |
| `toolkit.py masalah <id>` | Gejala, sebab, langkah perbaikan sah, apakah butuh tangan user |
| `toolkit.py catat <id> <catatan>` | Catat kejadian masalah bertanggal ke `state/masalah-log.jsonl` |
| `toolkit.py plan/record/state/template` | Terusan ke prsocial-fast (antrean bayaran tertinggi, pencatat keadaan) |
| `toolkit.py bukti <username> [--join\|--start-bot]` | Terusan ke telegram_proof.py (screenshot bukti Telegram asli) |

## Masalah yang dicakup (`masalah.json`)

- `tiktok-403` — login TikTok ditolak cloud; cadangan login manual sekali
  user sebagai @rin85o, sesi tersimpan sesudahnya.
- `instagram-try-again-later` — cooldown 6 jam, batch turun maks 10/run.
- `slot-habis` — tandai per tugas, jangan coba ulang run sama, tugas baru
  + bayaran tertinggi dulu, run 2 jam menangkap slot baru.
- `x-403` — X hanya bila cek otomatis terbukti tanpa membuka x.com.
- `premium-manual` — Premium dicek dulu; manual/berbayar/aplikasi baru
  dilaporkan persis, tidak dikerjakan.
- `relay-vm-mati` — relay proxy VM mati; `fix-relay`.
- `profil-telegram-sibuk` — satu profil satu sesi; antre `--wait-free`.

## Aturan yang tidak dilanggar toolkit ini

Follow/like/join gratis saja. Tanpa hack menembus cooldown atau slot,
tanpa bukti palsu, tanpa posting/komen/repost, tanpa withdraw/bayar,
tanpa akun baru. Jadwal run tiap 2 jam tidak diubah alat ini.
