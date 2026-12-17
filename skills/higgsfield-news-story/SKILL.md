# Higgsfield News Story — video story berita & GitHub, vertikal 9:16

Skill ini membuat video story vertikal (30–60 detik, 4–6 scene) dari berita
terverifikasi atau informasi GitHub, memakai Higgsfield (higgsfield.ai).
Kekuatan Higgsfield: gerakan kamera sinematik (Cinema Studio), banyak model
video dalam satu tempat, dan karakter yang konsisten antar scene (Soul).

## Gerbang keras — baca dulu, jangan dilewati

1. **Higgsfield itu BERBAYAR. Paket gratisnya tidak bisa membuat video.**
   Paket Free hanya untuk melihat-lihat situs (0 kredit, tanpa video).
   Paket berbayar mulai sekitar US$15–19/bulan (Starter, 200–270 kredit).
   API-nya ("Open Higgsfield") bayar per generate dalam dolar AS, tanpa
   langganan — perlu kartu + top-up saldo. Ada tawaran kredit awal US$15
   setelah verifikasi email bisnis + tambah kartu (per Oktober 2026).
   **Jangan pernah membujuk user membayar, jangan top-up tanpa persetujuan
   eksplisit user, dan jangan mengarang bahwa ada cara gratis.**
2. **Higgsfield BELUM terhubung di Muse.** Tidak ada konektor Higgsfield di
   sini. Dua rute yang bisa dipakai:
   - **Rute A — manual (web):** user generate sendiri di higgsfield.ai
     mengikuti daftar shot + prompt dari skill ini. Muse menyiapkan
     storyboard, prompt, dan narasi; user yang menekan generate.
   - **Rute B — API:** setelah user punya akun + saldo, pasang konektor
     sendiri mengikuti skill `custom_connector_setup`, kunci API disimpan
     lewat Secure Vault (jangan pernah tulis kunci di chat/file biasa).
     MCP resmi Higgsfield (`https://mcp.higgsfield.ai/mcp`, OAuth, butuh
     langganan aktif) adalah untuk Claude/ChatGPT — bukan untuk Muse.
3. **Wilayah belum teruji.** Generate video AI sebelumnya terblokir 403
   untuk akun/wilayah user. Higgsfield belum pernah dicoba dari sini.
   Selalu uji dulu dengan satu generate termurah sebelum merencanakan
   satu story penuh. Kalau Higgsfield gagal/diblokir, jangan mengakali
   blokir wilayah (VPN dsb.) — pakai fallback gratis: `bang-motion`
   (kartun) atau gaya diorama voxel / flat UI explainer di proyek Remotion.
4. **Fakta dulu, video belakangan.** Aturan yang sama dengan semua konten
   berita: buka sumber aslinya, salin angka persis dari sumber, jangan
   mengarang angka. Untuk GitHub: cek repo lewat konektor GitHub — nama,
   bintang, lisensi, commit terakhir, dan apa fungsinya dalam satu kalimat.

## Rute gratis dan otomatis di Muse (tanpa Higgsfield)

Penting: video AI (Higgsfield) dan video motion yang selama ini dibuat di
Muse adalah dua hal berbeda.

- **Video AI** (Higgsfield, Kling, Veo, Sora): tiap klip dihitung oleh model
  video berbayar di server mereka. Makanya berbayar dan butuh akun.
- **Video motion** (Remotion, bang-motion, animate, Manim): dirender
  dari kode di VM ini (HTML/CSS/GSAP, kanvas, atau gambar yang digerakkan
  frame demi frame). Tidak ada model video AI di dalamnya — makanya gratis,
  otomatis di Muse, dan tidak kena blokir wilayah.

Jadi story yang sama bisa dibuat **gratis dan otomatis** dengan memakai
storyboard skill ini sebagai naskah, tapi rendernya diganti:

- **Mode gratis — kartun berkarakter:** pakai skill `bang-motion` (gaya
  Kartun Panggung, ada tokoh dan latar yang hidup). Cocok untuk story
  berita yang butuh suasana dan tokoh.
- **Mode gratis — diorama voxel:** bangun diorama voxel isometrik di
  proyek Remotion `~/workspace/...` (contoh:
  komposisi QuantumVoxel) — satu perjalanan kamera tanpa potongan,
  progress dots, caption karaoke. Cocok untuk story berita yang butuh
  dunia yang hidup.
- **Mode gratis — flat UI explainer:** gaya effendidik (navy + grid
  blueprint, tipografi raksasa, kartu UI, gauge/counter, radar) di
  proyek Remotion yang sama. Cocok untuk story berita angka/data dan
  info GitHub.
- **Mode gratis — animasi kanvas:** pakai skill `animate` untuk
  penjelasan konsep yang ringan.

**Aturan pemilihan mode:** bila user minta gratis atau otomatis di Muse,
pakai Mode gratis di atas — jangan tawarkan Higgsfield berbayar. Pakai
Higgsfield hanya bila user secara eksplisit setuju memakai yang berbayar.
Gerakan kamera di storyboard (dolly, zoom, pan) tetap dipakai sebagai
arahan gerak di mode gratis, diterjemahkan ke gerakan kode (GSAP/Remotion),
bukan ke generate AI.

## Format story

- **Rasio 9:16 vertikal, 30–60 detik, 4–6 scene.** Satu ide per scene.
- **Hook di 3 detik pertama:** fakta paling mengejutkan + gerakan kamera
  yang kuat (crash zoom / dolly in).
- **Teks layar besar dan sedikit:** maksimal 6–8 kata per scene, judul
  putih tebal di atas panel semi-transparan (seperti format gambar FB).
- **Narasi Bahasa Indonesia santai**, suara yang user setujui untuk berita
  (`vg_id_m22`), dibuat dengan skill `spoken_audio`.
- **Penutup:** sumber berita + akun user (IG @akunmu, FB pengguna Dwi
  Kurniawan) sebagai teks di layar akhir atau footer, sesuai permintaan.
- **Caption pendamping** (untuk FB/IG): ringkasan kata sendiri, tautan
  sumber, pertanyaan komentar — mengikuti aturan konten FB harian.

## Resep scene

| # | Scene | Gerakan kamera Higgsfield | Model hemat | Durasi |
|---|-------|---------------------------|-------------|--------|
| 1 | Hook (fakta paling kuat) | Crash zoom / Dolly in | Kling 2.5 | 4–5 dtk |
| 2 | Konteks (apa yang terjadi) | Slow pan / Tracking | Kling 2.5 | 6–8 dtk |
| 3 | Angka/bukti (data kunci) | Static + teks besar, atau Orbit 360 | DoP / gambar Soul | 6–8 dtk |
| 4 | Dampak (kenapa penting buat penonton) | Crane up / Drone flyover | Kling 2.5 | 6–8 dtk |
| 5 | Penutup + sumber | Dolly out | Kling 2.5 | 4–5 dtk |

- **Gambar dulu, video kemudian (hemat):** buat 1 gambar kunci per scene
  dengan Soul 2 (murah, ~US$0,0032/gambar), lalu ubah gambar jadi video
  pendek (image-to-video) dengan gerakan kamera di atas.
- **Karakter konsisten:** pakai SATU gambar referensi Soul yang sama untuk
  semua scene yang menampilkan tokoh yang sama. Jangan membuat wajah orang
  sungguhan yang nyata — tokoh harus ilustrasi/gaya kartun, bukan foto
  jurnalistik palsu.

## Aturan prompt

- **Prompt ke model ditulis dalam Bahasa Inggris** (model video bekerja
  paling baik dengan prompt Inggris). Narasi dan teks layar tetap Bahasa
  Indonesia.
- Satu prompt = satu shot: subjek + aksi + kamera + cahaya + suasana.
  Contoh: `A young Indonesian teacher in a bright classroom holds up a
  smartphone showing a news app, slow dolly in, warm morning light,
  cinematic, vertical 9:16`.
- Jangan meminta teks panjang di dalam video hasil generate — teks rawan
  typo. Teks ditambahkan belakangan saat perakitan (CapCut gratis / ffmpeg
  / Remotion), bukan di dalam generate.
- Simpan prompt tiap scene di file storyboard supaya bisa diulang dan
  diperbaiki tanpa menebak ulang.

## Biaya — hitung dulu, tampilkan ke user, baru generate

Tarif API resmi (blog Higgsfield, September 2026; cek ulang di
higgsfield.ai/pricing sebelum janji biaya):

- DoP (video): ~US$0,125 per generate.
- Kling 2.5: ~US$0,042/detik — klip 5 detik ≈ US$0,21.
- Kling 2.6: ~US$0,07/detik. Seedance 2.5: ~US$0,0738/detik.
- Kling 3.0: ~US$0,112/detik — klip 10 detik ≈ US$1,12.
- Soul 2 / Soul Cinema (gambar): ~US$0,0032/gambar.
- Gagal generate tidak ditagih (API). Saldo kedaluwarsa 1 tahun setelah
  top-up. Output disimpan Higgsfield minimal 7 hari — unduh segera.

Contoh anggaran 1 story (5 scene × 5 detik, Kling 2.5): ≈ US$1,05 plus
gambar Soul. Tulis anggaran ini di storyboard dan minta user menyetujui
sebelum generate apa pun. Detail lengkap di `references/cost-guide.md`.

## Alur kerja

1. **Verifikasi fakta.** Buka sumber berita / repo GitHub. Catat: judul,
   angka kunci, nama sumber + URL, tanggal. Untuk GitHub: bintang, lisensi,
   commit terakhir, fungsi repo, dan catatan risiko (mis. arsip, demo saja,
   klaim penghasilan belum terverifikasi).
2. **Storyboard.** Tulis tabel scene (lihat `references/prompt-template.md`):
   tiap scene berisi ide, teks layar, narasi Indonesia, prompt Inggris,
   gerakan kamera, model, durasi, dan biaya. Total durasi 30–60 detik.
3. **Tampilkan storyboard + total biaya ke user dan minta persetujuan.**
   Jangan generate sebelum user setuju. Bila user belum punya akun/saldo
   Higgsfield, berhenti di sini dan tawarkan Rute A (manual) atau fallback
   Remotion/bang-motion.
4. **Generate.** Rute A: user generate di web mengikuti storyboard. Rute B:
   panggil API per scene (asinkron: kirim, terima request ID, poll status
   / webhook, unduh hasil). Simpan semua klip + gambar di folder proyek.
5. **Rakit.** Gabungkan klip (CapCut gratis / ffmpeg), tambahkan narasi
   `vg_id_m22`, musik latar pelan, teks layar besar, dan layar akhir
   sumber + akun. Rasio akhir 9:16.
6. **Periksa.** Tonton video dari awal sampai akhir sebelum diserahkan.
   Cocokkan setiap angka di layar dengan sumber. Periksa narasi, musik,
   dan tidak ada scene yang diam/beku.
7. **Serahkan.** Kirim MP4 dari `~/workspace/...` beserta nama
   sumber, angka terverifikasi, dan biaya aktual yang terpakai. Katakan
   jujur bila ada yang tidak bisa diperiksa.

## Batasan yang harus diakui

- Tidak ada generate gratis yang layak pakai di Higgsfield.
- Harga dan katalog model berubah-ubah; selalu cek halaman harga resmi.
- Video hasil generate berdurasi pendek per klip (umumnya 5–10 detik);
  story panjang harus dirakit dari beberapa klip.
- Ketentuan Higgsfield mengizinkan pelatihan model dari input/output
  kecuali ada perjanjian Enterprise — jangan generate memakai materi
  rahasia/pribadi.
- Jangan memakai Higgsfield untuk membuat foto/video palsu yang
  menyerupai peristiwa nyata atau orang nyata.

## Referensi

- Situs resmi: https://higgsfield.ai — harga: https://higgsfield.ai/pricing
- API: https://higgsfield.ai/blog/higgsfield-api (Open Higgsfield)
- MCP resmi: https://mcp.higgsfield.ai/mcp (OAuth; butuh langganan aktif)
- Skill resmi Higgsfield untuk Claude Code: `npx skills add higgsfield-ai/skills`
- Studio open-source (butuh kunci API sendiri): open-higgsfield
  (wide-trace), Open-Higgsfield-AI (Autom8AI), Open-Generative-AI
  (anil-matcha) di GitHub.
