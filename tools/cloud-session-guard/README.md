# Penjaga Sesi Cloud

Dibangun 28 Des 2026 atas perintah user: "Kembangkan Dan upgrade lagi untuk
penjaga sesi cloud 3x lebih Dari sebelumnya".

## Apa yang lebih kuat dari sebelumnya

Sebelumnya cloud **tidak punya penjaga sama sekali**: sesi hilang baru
ketahuan saat tugas gagal, tanpa riwayat, tanpa beda antara 403 dan logout,
dan tanpa aturan kapan harus memanggil user.

Sekarang:

1. **Registri sesi** (`registry.json`) — Telegram Web profil Default cloud
   (@SIGMA393, login sejak 26 Des 2026), X cloud @celbab1111, dan profil
   "Telegram Akun 2" (pbc73ad747472, kosong, mode diam). Tiap sesi punya
   tanda login, tanda logout/QR, frekuensi cek, dan ambang alert.
2. **State machine + riwayat** (`state.json`, `history.jsonl`) — skor
   kesehatan per sesi, deteksi transisi login->QR / QR->login / 403 / blank /
   timeout, dan catatan tiap cek.
3. **Anti-flap** — alert hanya bila keadaan buruk terkonfirmasi 2 cek
   berurutan; tidak alert ulang selama keadaan buruk menetap; pemulihan
   tercatat. Keadaan netral (403, blank, timeout) tidak dihitung sebagai
   logout: 403 X bukan sesi hilang.
4. **Anti-cek-paralel** — kunci per profil cloud; cek kedua yang bersamaan
   ditolak tercatat, bukan menumpuk.
5. **Backoff + jitter** — saran jarak cek berikutnya membesar saat keadaan
   buruk, supaya tidak menghajar situs yang sedang bermasalah.
6. **Playbook pemulihan bertingkat yang aman** — reload sekali, cek varian
   halaman (/a/ lalu /k/ untuk Telegram), tunggu, lalu berhenti dan alert
   user untuk login QR. Dilarang ping-pong, dilarang login pengganti,
   dilarang membuka sesi Telegram kedua di profil lain.
7. **Jadwal cek berkala** — cron `cloud-session-guard-6h` tiap 6 jam menit
   :23 WIB (digeser dari penjaga VM :38 dan :08), read-only satu tab,
   diam bila sehat, alert ke chat utama + LAPORAN BOT MICRO TELEGRAM hanya
   bila terkonfirmasi buruk.

## CLI

```bash
python3 ~/workspace/tools/cloud-session-guard/cloud_guard.py status
python3 ~/workspace/tools/cloud-session-guard/cloud_guard.py health
python3 ~/workspace/tools/cloud-session-guard/cloud_guard.py history --limit 20
python3 ~/workspace/tools/cloud-session-guard/cloud_guard.py record-check \
  telegram-default-cloud logged_in --detail "daftar chat tampil"
# observed: logged_in|qr|logged_out|blocked_403|blank|timeout|error|unknown
```

Uji simulasi: `python3 tests/test_cloud_guard.py` (12 pemeriksaan: transisi
login->QR, anti-flap, alert terkonfirmasi, pemulihan, 403 netral, profil
kosong diam, kunci paralel, status/health/history).

## Rencana penambahan akun media sosial

Disiapkan 28 Des 2026 atas rencana user menambah akun media sosial.
**Belum ada yang login, belum ada profil baru dibuat, dan jadwal tidak
diubah.** Enam entri `planned-silent` di `registry.json`:

1. Instagram `@rettyi546` — login tersimpan ada, sesi cloud pernah aktif
   18 Des 2026, keadaan sekarang belum dicek.
2. TikTok — login Google pernah soft-block 26 Des 2026, username belum
   diketahui.
3. YouTube `@MuhamadShobirin-gi6zv`.
4. Facebook — belum ada login tersimpan.
5. Threads — username/hubungan akun belum diverifikasi.
6. Discord — username belum diverifikasi di registri ini.

Mode `planned-silent` berarti: **tidak ikut cek berkala, tidak pernah
alert, dan tidak dihitung di skor kesehatan**, sampai user mengaktifkan
akun itu satu per satu. Entri ini hanya tempat yang sudah disiapkan,
bukan bukti sesi ada atau sehat.

### Aturan rumah dan aktivasi

- **Satu akun satu profil.** Tiap akun media sosial mendapat profil
  browser khusus sendiri; jangan mencampur beberapa akun/platform dalam
  satu profil, dan jangan membuka akun yang sama di dua rumah sekaligus
  tanpa keputusan user.
- **Urutan aktivasi per akun:** (1) user login sendiri lewat jalur aman
  (takeover/QR/kartu login resmi; OTP/password tidak lewat chat),
  (2) verifikasi username/akun yang tampil benar milik user,
  (3) ubah entri dari `planned-silent` menjadi aktif dan tetapkan
  frekuensi cek + ambang alert, (4) baru jalankan tugas di akun itu.
  Jangan membalik urutan ini.
- **Rekomendasi rumah per platform:**
  - Instagram, TikTok, Facebook, Threads: **VM profil khusus** bila
    tugasnya terjadwal/sering, karena sesi bisa di-snapshot dan
    dipulihkan penjaga VM; cloud hanya cukup sebagai alarm bila
    pemakaian sesekali. Threads mengikuti rumah Instagram bila akunnya
    terhubung.
  - YouTube dan Discord: **cloud cukup** untuk alarm dan tugas web
    sesekali; pindah ke VM profil khusus bila butuh snapshot atau
    jadwal ketat.

### Aturan anti-ban

- Jeda manusiawi dan acak antaraksi; jangan aksi beruntun seperti mesin.
- Batas aksi harian per platform ditetapkan sebelum tugas pertama jalan,
  mulai dari batas kecil.
- **Berhenti segera** saat muncul challenge, captcha, checkpoint,
  soft-block, limit, atau peringatan akun; jangan mengulang login/aksi
  untuk menembusnya, catat dan laporkan ke user.
- Posting, follow/unfollow, like/komentar massal, DM, dan join
  grup/channel atas nama user **butuh persetujuan user** per cakupan
  tugas; mode rencana ini tidak memberi izin apa pun.
- Reward/tugas hanya dihitung bila terbukti di saldo/status platform.

## Batas jujur

Ini **alarm + playbook**, bukan penjaga setara VM:

- File profil cloud tidak bisa diakses dari VM, jadi **tidak ada snapshot
  dan tidak ada restore sesi cloud**. Sesi yang hilang tidak bisa
  dikembalikan alat.
- Alat tidak login sendiri, tidak meminta/menyimpan OTP, password, atau
  token, dan tidak pernah logout sesi cloud.
- Sesi cloud yang berubah jadi QR tetap butuh **login QR oleh user** dari
  HP. Nilai alat ini adalah tahu lebih cepat, membedakan penyebab
  (QR vs 403 vs blank), tidak panik pada gangguan sesaat, dan punya
  riwayat untuk membuktikan kapan sesi berubah.
- Bot Telegram terjadwal tetap di VM dengan penjaga super ketatnya; cloud
  tetap untuk tugas web dan cadangan.
