# prsocial-fast

Alat otomisasi ringan pendamping run pr.social. **Batas jujur:** cloud browser
bawaan tidak bisa dipasangi software custom di dalamnya. Alat ini hidup di VM
dan mengendalikan dari luar: menyiapkan antrean + instruksi ringkas agar agen
cloud melangkah lebih sedikit, dan mencatat keadaan antar-run.

- `fast.py plan <tasks.json>` — antrean Premium > TikTok > Instagram > X >
  Telegram, bayaran tertinggi; saring aksi terlarang/berbayar/manual-tanpa-bukti;
  hormati cooldown Instagram. Teruji 0,5 ms.
- `fast.py record '<json>'` — simpan saldo/On review/slot habis + delta.
- `fast.py state` / `template` — keadaan terakhir / instruksi cloud ringkas.
- `template-cloud.md` — instruksi run 1.474 karakter/188 kata, vs body cron lama
  3.042 karakter/420 kata (52% lebih pendek), aturan sama.
- `state/state.json` — keadaan persisten (saldo, cooldown, slot habis, riwayat).

## Perbaikan 29 Des 10:18 WIB (jangan ada tugas terlewat)
- Instagram batch maks 10/run sesudah cooldown 16:00 WIB (dari 20; alasan: Try Again Later 10:00).
- Slot habis ditandai per nama tugas (`slot_habis_tasks`), tidak dicoba ulang run sama; tugas baru diprioritaskan, lalu bayaran tertinggi; duplikat disaring.
- X hanya bila modal Start membuktikan cek otomatis tanpa x.com (403 cloud sejak 18 Des).
- Premium dicek paling dulu; manual/berbayar dilaporkan persis.
- TikTok 403: jangan duplikasi tugas browser berjalan; cadangan = login manual sekali user @rin85o di cloud browser, sesi tersimpan sesudahnya.
- Uji plan: 12 Instagram -> 10 lolos, slot habis/X-x.com/Premium manual tersaring benar.
