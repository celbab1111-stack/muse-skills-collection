# Muse Tools — otomasi di Secure VM

Satu pintu masuk: `python3 ~/workspace/tools/muse_tools.py <perintah>`

## Perintah

| Perintah | Fungsi |
|---|---|
| `status` | Ringkasan: deadline bounty + 8 sinyal terakhir dari DB |
| `scan` | Scan crypto 6 koin × 4 TF (5m/15m/30m/1h), simpan ke SQLite, lalu evaluasi akurasi sinyal lama. Dry-run: tidak kirim Telegram. |
| `accuracy` | Evaluasi sinyal kuat lama: berapa yang kena TP1 / SL |
| `watch` | Hitung mundur deadline 4 bounty make.fun + cek file entri ada/tidak |
| `health` | Cek Binance, Telegram getMe, disk, file penting. Token tidak pernah ditampilkan. |
| `detect-chat` | Baca getUpdates; kalau kamu sudah /start @Musepredictbot, simpan Chat ID ke `state/telegram_chat.json` |
| `send-test` | Kirim pesan tes ke Chat ID tersimpan |
| `scan-send` | Scan lalu kirim sinyal kuat baru via Telegram (tidak kirim apa pun bila Chat ID belum ada) |

## File

- `muse_tools.py` — CLI utama
- `crypto_engine.py` — scan + SQLite (`state/crypto.db`) + dedup sinyal 15 menit + evaluasi outcome
- `bounty_watcher.py` — deadline terverifikasi dari GOAL.md / MEMORY.md
- `health.py` — health check
- `state/crypto.db` — riwayat sinyal & harga (dibuat otomatis saat scan pertama)
- `logs/` — tempat log kalau nanti dijalankan terjadwal

## Yang belum aktif (butuh keputusanmu)

1. **Kirim Telegram otomatis** — butuh token BotFather yang benar + Chat ID. Saat ini getMe masih 404, jadi belum bisa kirim. Setelah token benar, scan bisa jalan tiap 15 menit via cron dan hanya kirim sinyal kuat baru (skor ≥40, dedup 15 menit).
2. **Pengingat deadline bring-the-humans** — deadline 17 Nov 01:00 WIB. Bisa dipasang pengingat sekali sebelum deadline, tapi login baru harus kamu setujui saat itu juga (kode cuma 15 menit).
3. **Dashboard live** — dashboard sekarang snapshot 15 Nov 11:17 WIB. Engine ini menyimpan data live tiap scan, jadi dashboard bisa dibaca dari `state/crypto.db` kapan saja.

## Keamanan

- Tidak ada tool di sini yang submit bounty, bayar, atau kirim pesan keluar tanpa persetujuanmu.
- Tidak ada token/kunci yang ditulis ke file ini atau ditampilkan di log.
- Indikator reuse dari `~/workspace/crypto-signal-bot/bot.py` yang sudah teruji dry-run, supaya tidak ada dua logika sinyal yang berbeda hasil.
