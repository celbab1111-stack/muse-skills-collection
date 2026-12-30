# Penjaga Sesi Media Sosial per Akun

Kerangka generik penjaga sesi + pemulihan untuk setiap akun media sosial.
Dibangun 28 Des 2026 atas perintah user. Belum ada akun asli yang dipasang;
folder akun dibuat satu per satu saat user siap login.

## Prinsip

- **Satu akun = satu folder profil Chromium VM sendiri** di
  `~/workspace/social-profiles/<platform>-<username>/`, satu penjaga,
  satu antre, satu log. Akun tidak pernah dicampur dalam satu profil.
- **Snapshot hanya saat login terverifikasi** (record-state `logged_in`
  segar ≤24 jam, atau `--verified-login` sesudah cek read-only agen).
  Manifest sha256, simpan 7 generasi, test-restore di salinan.
- **Restore menolak backup tak terverifikasi**, dan hanya **satu percobaan
  pulih per insiden**, lalu berhenti dan lapor user. Dilarang ping-pong.
- **Scope proses mutlak per folder**: penjaga hanya melihat/mematikan proses
  yang `--user-data-dir`-nya persis folder profil akun itu, diverifikasi
  ulang dari `/proc` sebelum SIGTERM. Proses akun lain tidak pernah disentuh.
- **Challenge/limit = STOP TOTAL**, bukan retry. Itu tanda platform
  mencurigai aktivitas; memaksa lanjut memperbesar risiko ban.
- Alat **tidak login sendiri**, tidak meminta/menyimpan OTP, password, token.
  Login selalu oleh user lewat jalur aman (kartu Secure Vault / QR HP).

## Adapter platform

`platforms.json` berisi config per platform (bukan kode khusus):
Instagram, TikTok, Facebook, Threads, YouTube, X, Discord, Telegram —
URL cek, tanda login, tanda logout/challenge/limit, aturan berhenti, dan
rekomendasi rumah:

- **VM** (snapshot+restore penuh): Instagram, TikTok, Facebook, Threads, Telegram.
- **Cloud** (alarm saja): YouTube, X, Discord — kecuali nanti ada tugas
  terjadwal yang disetujui user.

Penjaga Telegram dan penjaga cloud yang sudah jalan **tidak diubah** oleh
kerangka ini. Akun Telegram baru boleh memakai kerangka ini; akun lama tetap
di penjaga lamanya.

## Cara menambah akun baru, langkah demi langkah

1. Buat folder akun (belum login, mode `planned-empty`):
   `python3 social_guard.py init-account instagram <username>`
2. User login **sekali** di profil itu lewat jalur aman. Agen membuka
   Chromium dengan `--user-data-dir=~/workspace/social-profiles/<akun>/profile`
   dan user mengisi login/QR sendiri. Jangan kirim OTP/password ke chat.
3. Agen verifikasi read-only: username yang tampil benar milik user,
   tidak ada challenge/limit.
4. Catat keadaan: `python3 social_guard.py record-state <akun> logged_in --detail "terverifikasi"`
5. Snapshot pertama: `python3 social_guard.py backup <akun>` lalu
   `python3 social_guard.py test-restore <akun>`.
6. Baru sesudah itu: aktifkan entri penjaga di registri, tetapkan frekuensi
   cek, dan jalankan tugas. Jadwal cron per akun dibuat saat aktivasi,
   digeser menitnya dari penjaga lain, diam bila sehat.
7. Tugas yang jalan wajib heartbeat berkala:
   `python3 social_guard.py heartbeat <akun>`.

## CLI

- `init-account <platform> <username> [--home vm|cloud]`
- `list` / `status [akun]` / `verify <akun>`
- `record-state <akun> logged_in|logged_out|challenge|limit|blocked|unknown [--detail ...]`
- `backup <akun> [--verified-login]` / `test-restore <akun>` / `restore <akun>`
- `check-and-repair <akun>` — yatim dibersihkan (scope sendiri), logout →
  satu percobaan restore, challenge/limit → STOP_TOTAL, login sehat → snapshot.
- `heartbeat <akun>`

Root bisa diganti untuk uji: `SOCIAL_GUARD_ROOT=/path/uji`.

## Integrasi registri cloud-session-guard

Entri `planned-silent` di `~/workspace/tools/cloud-session-guard/registry.json`
(Instagram, TikTok, YouTube, Facebook, Threads, Discord) adalah slot rencana.
Saat user mengaktifkan satu akun:

- Rumah **VM**: jalankan `init-account` di sini, login, snapshot pertama,
  lalu ubah entri registri cloud menjadi mode aktif dengan catatan rumah VM
  (registri tetap jadi papan status; pemulihan dikerjakan penjaga VM ini).
- Rumah **cloud**: entri registri diubah dari `planned-silent` menjadi
  `active`, tetapkan frekuensi cek dan ambang alert; penjaga cloud hanya
  alarm + playbook, tanpa snapshot.

## Batas jujur

- **Pemulihan penuh hanya di VM.** File profil cloud tidak bisa diakses dari
  VM, jadi sesi cloud tidak bisa di-snapshot/restore; cloud hanya alarm.
- **Challenge, limit, checkpoint, ban dari platform tidak bisa dipulihkan
  alat.** Harus user yang melewatinya, dan memaksa retry memperburuk risiko.
- **Cookie yang kedaluwarsa/diputus di server platform** tetap butuh login
  ulang user, snapshot sebagus apa pun tidak menghidupkannya.
- Snapshot tersimpan lokal di VM, tidak diunggah ke mana pun.

## Uji

`python3 tests/test_social_guard.py` — 18 uji profil dummy di folder
sementara: init, penolakan backup sebelum login, snapshot, test-restore,
korupsi simulasi + restore, penolakan restore kedua, penolakan backup
rusak, challenge stop-total, scope silang antar dua profil, kunci paralel,
heartbeat. Folder dummy dibersihkan otomatis sesudah uji.

## v2 (28 Des 2026): anti-macet, anti-timeout, anti-hilang, anti-tendang

### Anti-macet
- **Watchdog heartbeat dua arah**: tugas menulis heartbeat + langkah terakhir
  (`heartbeat --step ... --task ...`), penjaga menilai umur heartbeat dengan
  ambang lambat/macet per platform (`watchdog` di `platforms.json`).
  Tangga pemulihan: tunggu → sinyal lunak → tutup bersih profil sendiri →
  minta buka ulang → restore snapshot bila korup → berhenti+lapor.
  Proses profil lain tidak pernah disentuh.
- **Deteksi zombie/yatim + CPU/RAM per profil** di `status` (`processes_info`).
- **Gerbang beban global** (`load-gate`): load/RAM melewati ambang = tugas
  baru ditunda dan tercatat, bukan dipaksa sampai timeout.
- **Circuit breaker per akun**: gagal beruntun membuka breaker, jeda
  bertingkat, half-open tepat satu percobaan, sukses menutup lagi.
  Challenge/limit langsung membuka breaker panjang (24 jam) + STOP TOTAL.

### Anti-timeout
- **Timeout bertingkat per langkah** di config platform: muat halaman,
  tunggu elemen, aksi, verifikasi, deadline total tugas (`timeouts`).
- **Retry terbatas** backoff+jitter, hanya langkah idempoten.
- **Checkpoint progres** (`task-checkpoint`/`task-resume`): resume dari
  langkah terakhir; aksi tak-terverifikasi tidak diulang sebelum cek keadaan.
- **Antre prioritas** (`queue-add/list/next`): prioritas + anti-starvation
  (prioritas efektif naik seiring tunggu) + batas tunggu adaptif; yang
  kedaluwarsa di-skip dan tercatat jelas.

### Anti-hilang
- **Snapshot berlapis**: `--reason login|pre-risk|post-success|periodic`
  (post-success otomatis di `task-end success`). 7 generasi, manifest sha256.
- **Snapshot bagus terakhir immutable** (`backups/IMMUTABLE.json`): tidak
  tertimpa keadaan logout/QR/challenge (snapshot saat logout ditolak),
  tidak ter-pruning kuota, tidak bisa dihapus.
- **Salinan kedua lokal** di `~/workspace/social-profiles-backup/<akun>/`
  terverifikasi checksum tiap sinkron. **Tidak diunggah ke mana pun** tanpa
  persetujuan user. Snapshot utama hilang/rusak → restore jatuh ke salinan kedua.
- **Anti-hapus**: `delete-profile` selalu ditolak penjaga;
  `delete-snapshot` butuh `--confirm <nama-akun>` dan menolak immutable.
- **Deteksi hilang dini**: profil kosong/cookie/IndexedDB hilang = insiden
  hilang, restore otomatis satu kali, laporan sebelum-sesudah.
- **Drill restore** (`drill`): latihan pulih di salinan + verifikasi salinan
  kedua, hasil tercatat di metrik.
- **Registri anti-hilang** (`sync-registry`): semua akun, platform, username,
  rumah, snapshot terakhir, keadaan terakhir dalam satu
  `~/workspace/social-profiles/registry.json`, sinkron baca-saja dengan slot
  planned-silent cloud-session-guard.

### Anti-tendang
- **Satu proses/tugas per profil dikunci keras** (`task-begin`): proses kedua
  ditolak SEBELUM membuka platform. Satu akun tidak dibuka bersamaan di
  VM+cloud+perangkat oleh alat.
- **Deteksi tendangan terklasifikasi**: `challenge_platform`, `server_cut`
  (session expired/terminated/login lokasi baru), `corrupt_local`
  (blank/cookie/IndexedDB), `blocked_network` — penanganan beda, tercatat
  di log + metrik (`kick_*`).
- **Anti ping-pong**: maks satu restore per insiden, lalu berhenti+lapor.
  Dilarang login ulang sendiri, sesi pengganti cloud/perangkat, retry challenge.
- Penjaga tidak menendang tugas sah: scope per folder, pemilik ber-heartbeat
  tidak dimatikan, tutup browser bersih dicatat di `task-end`.

### Lainnya
- Kuota disk snapshot + pruning aman, `self-test` satu perintah,
  `metrics` per akun (sukses/gagal/macet/timeout/pulih/drill), rotasi log.

### Batas jujur v2
- Macet/challenge dari sisi platform tetap STOP+lapor; timeout jaringan
  server tidak bisa dihilangkan, hanya ditangani tanpa merusak sesi.
- Hilang karena server platform memutus/mengunci akun tidak bisa dipulihkan
  snapshot; butuh login/verifikasi user.
- Tendangan dari server (terminate session, checkpoint, ban) hanya bisa
  dideteksi cepat dan dilaporkan, tidak bisa dicegah alat.

Uji v2: `python3 tests/test_social_guard.py` — 45 uji dummy (18 lama +
27 baru): watchdog macet scope sendiri, breaker buka/half-open/tutup,
checkpoint resume, antre prioritas+skip, gerbang beban, pruning kuota,
snapshot immutable tidak tertimpa logout, hapus tanpa konfirmasi ditolak,
profil+snapshot utama hilang pulih dari salinan kedua, drill, proses kedua
ditolak, logout tiba-tiba terklasifikasi, registri, metrik.
