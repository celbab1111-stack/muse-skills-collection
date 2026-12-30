# Pendaftaran berurutan — ai-free-router

Dibuat 11 Des 2026. Pendaftaran akun baru tidak bisa dilakukan dari
browser VM ini (browser hanya untuk login akun yang sudah ada), jadi
langkah daftarnya dilakukan user sekali per provider di browsernya
sendiri. Semua langkah lain — adapter, Secure Vault, tes, aktivasi
router — dikerjakan dari VM setelah API key masuk lewat Secure Vault.
Jangan pernah kirim API key / password lewat chat.

Email yang dipakai untuk semua provider: email user yang biasa
(celbab1111@gmail.com), supaya tidak jadi akun ganda. Jangan tambah
kartu kredit di provider mana pun untuk jalur gratis ini.

## Urutan yang disarankan (berdasarkan temuan 11 Des 2026)

Urutan diubah dari urutan katalog karena nilai jangka panjangnya beda:
Groq dan Cloudflare reset harian, NVIDIA mungkin verifikasi HP,
Scaleway kuotanya sekali pakai.

### 1. Groq — paling gampang, reset harian
- Daftar di Groq Console (console.groq.com) dengan email/Google/GitHub,
  tanpa kartu.
- Menu API Keys -> Create API Key, beri nama `ai-free-router`.
- Key hanya ditampilkan sekali. Simpan langsung lewat tautan Secure
  Vault yang dibuatkan asisten, jangan tempel di chat.
- Setelah itu: asisten buat custom connector Groq, tes 1 panggilan,
  ubah status di providers.json jadi active.

### 2. Cloudflare Workers AI — reset harian
- Daftar Cloudflare (dash.cloudflare.com/sign-up) email + password,
  verifikasi email, tanpa kartu di Workers Free.
- Dashboard -> Workers AI -> Use REST API -> Create a Workers AI API
  Token. Token hanya ditampilkan sekali.
- Catat juga Account ID (bukan rahasia, tapi wajib ada di URL API).
- Token masuk Secure Vault; Account ID boleh disampaikan ke asisten.
- Setelah itu: custom connector + tes + aktivasi seperti Groq.
- Ingat: 10.000 Neurons/hari untuk seluruh akun, reset 00:00 UTC.
  Di Workers Free request gagal setelah cap, bukan ditagih.

### 3. NVIDIA NIM — kuota besar, mungkin verifikasi HP
- Daftar NVIDIA Developer Program di build.nvidia.com, tanpa kartu.
  Mungkin diminta verifikasi nomor HP negara yang didukung.
- Buka halaman model free endpoint -> Get API Key. Key `nvapi-`
  hanya ditampilkan sekali, masuk Secure Vault.
- Catatan: layanan trial/prototyping, input-output dapat dicatat
  NVIDIA untuk perbaikan produk. Jangan kirim data sensitif ke sini.
  Key baru kadang bisa list model tapi chat 404; tes wajib sebelum
  diaktifkan di router.

### 4. Scaleway — terakhir, kuota sekali pakai
- Daftar Scaleway dengan email, tanpa kartu.
- Buat API key di dashboard, masuk Secure Vault.
- PERINGATAN: kuota gratisnya 1.000.000 token SEKALI, bukan reset
  harian/bulanan yang dipublikasikan. Setelah habis, billing
  per-token mulai berlaku. Jangan tambah kartu; router harus
  berhenti memakai Scaleway sebelum kuota habis. Karena itu
  Scaleway ditaruh terakhir dan prioritas routing-nya paling rendah
  di antara cadangan berbatas waktu.

## Setelah tiap provider selesai

1. Asisten buat custom connector + wrapper Secure Vault.
2. Tes 1 panggilan kecil, verifikasi jawaban.
3. Ubah `status` provider di `providers.json` jadi `active`.
4. `python3 ~/workspace/tools/ai-free-router/router.py status`
   harus menunjukkan provider itu SIAP.
5. Lanjut provider berikutnya. Satu-satu, jangan paralel, supaya
   kalau ada yang gagal verifikasi, jelas berhentinya di mana.
