# UI References — Referensi Desain Anti-Slop (Layanan Web)

Sumber: postingan Threads @dionis_.s (5 Des 2026) "6 tools that actually fix your agent's UI", dipilih pengguna pengguna 7 Des 2026 untuk dipasang sebagai skill kerja pengembang sistem.

Tiga layanan di bawah ini BUKAN skill agen dan BUKAN gratis — semuanya layanan web berbayar. Dipasang di sini sebagai referensi kerja, bukan sebagai skill yang bisa dijalankan otomatis. Dua skill gratis dari postingan yang sama (Taste Skill dan Impeccable) sudah terpasang sebagai skill penuh di `~/workspace/...` dan `~/workspace/...`.

## 1. ThinkUI — thinkui.xyz (MCP, berbayar setelah trial)

Server MCP yang memberi agen referensi UI nyata: 1.565 screenshot produk asli, 277 produk, 3.802 komponen siap pakai, 1.698 ikon animasi, 1.114 referensi desain tertulis, 119 font/sistem.

- Cara pakai: tambah satu blok ke konfigurasi MCP agen (`https://thinkui.xyz/mcp`, header `Authorization: Bearer <KEY>`). Tanpa instalasi, tanpa kunci yang dirotasi harian.
- Harga: trial 3 hari (batal sebelum hari ke-3 = gratis) ATAU 12 panggilan gratis tanpa kartu. Setelah itu berbayar (cek halaman akun).
- Lisensi hasil: komponen/ikon/material MIT (boleh dipakai komersial); screenshot sebagian berlisensi permisif, sebagian hanya untuk studi (ditandai "do not ship" di hasil).
- Status di sini: BELUM terhubung — butuh akun + kunci dari pengguna. Jangan daftar sendiri tanpa izin pengguna. Bila pengguna daftar dan memberi kunci, simpan kunci HANYA lewat Secure Vault, jangan tulis di file ini.

## 2. Uizze — uizze.com ($9)

Alat referensi UI untuk agen AI: layar produk asli, alur (journey), dan materi desain berlisensi. Menunjukkan ke agen seperti apa "desain yang bagus" sebelum membangun.

- Status di sini: BELUM terdaftar (berbayar $9). Pakai hanya bila pengguna memutuskan berlangganan.

## 3. Outclass — outclass.design (AI → Figma, $9/bln Pro)

Perancang aplikasi AI: dari satu kalimat deskripsi, menghasilkan seluruh layar aplikasi mobile dalam satu sistem desain, bisa diedit visual (klik, seret, undo/version), lalu disalin ke Figma sebagai layer asli yang bisa diedit (Auto Layout, layer bernama, ikon vektor). Unduh PNG/HTML juga bisa.

- Harga: Pro $9/bln (100 kredit/bln, cukup 300+ layar); trial Pro 3 hari gratis dengan 5 kredit (perlu metode pembayaran via Razorpay, ada penahanan kecil sementara yang dikembalikan otomatis).
- Kegunaan: merancang layar aplikasi (mis. aplikasi skripsi, kedai makanan) lalu diekspor ke Figma sebagai titik awal — BUKAN pengganti build kode.
- Status di sini: BELUM terdaftar. Pakai hanya bila pengguna memutuskan mencoba trial.

## 4. Code and Chill — codeandchill.store/templates (katalog template, referensi ATM)

Sumber: ditemukan pengguna pengguna 8 Des 2026 ("apik nemen... alus nemen"), dicatat di sini sebagai referensi. Katalog 190+ template React/HTML (dashboard admin, SaaS console, CRM, toko online, landing page, sign-in screen), semuanya ada live preview di `demo.codeandchill.store/<nama>/`. Template berbayar per item (mis. Foundra $91 dari $130) — jangan beli tanpa izin pemilik akun. Cara pakai: ATM BAHASA DESAINNYA (layout, palet, komponen, gerak) ke stack sendiri, bukan menyalin kode/kontennya.

### Foundra — bahasa desain acuan (sudah dijelajahi 8 Des 2026)

- Layout: sidebar kiri MELAYANG membulat (floating, radius besar, ada margin dari tepi), latar near-black/ink, bisa diciutkan jadi rail ikon; tanpa topbar kaku, utilitas kecil di kanan atas. Mobile: rail ikon/menu toggle.
- Latar konten biru-abu pucat; kartu besar membulat, border lembut, shadow halus, whitespace lega; badge status/kategori berbentuk pil.
- Palet: ink black, powder blue/grey, aksen teal/biru muted untuk chart, aksen status kecil amber/merah. Font heading sans geometris ala Urbanist.
- Dark mode Light/Dark/System beralih instan (sidebar berbalik terang saat dark); Appearance customizer sangat dalam (preset palet, warna aksen, permukaan Solid/Glass, roundness, density, motion) — ini fitur terkuatnya.
- Tabel live search + filter pil (tanpa sorting/pagination); transisi halaman fade/slide; chart halus membulat.
- Keputusan pengguna 8 Des 2026: bahasa Foundra dipakai untuk aplikasi skripsi mahasiswa bimbingan NANTI saat mulai develop (Bab IV) — selama bimbingan Bab 1–3 jangan mulai. Penerapan pertama: Dasbor Berita dan Video dirombak gaya Foundra 8 Des 2026 malam.

### Template lain yang relevan buat pengguna (tandai dulu, ATM bila diminta)

- **Sorvo** — creator studio kanal video (frosted glass) → konten FB pengguna.
- **Kelpo / Murmura** — social media desk/manager (4–8 kanal).
- **Edgrove** — akademi online (kursus, tutor, siswa); **Lumora** — dashboard guru.
- **Kindro** — HR grup hotel (sage & lime) → Perhotelan/akreditasi.
- **Vessa** — stok & suplai brand → inventaris laundry.
- **Ordino** — tracking order gudang packing/shipping; **Parcelo** — packing order.
- **Tessel / Tandeo / Domira / Havena / Lumio** — keluarga frosted/dark glass bila pengguna mau gaya kaca.
- **Sylva** — CRM frosted glass, sidebar melipat jadi dock.

Bila pengguna menyebut nama template dari katalog ini, buka live preview-nya dulu (`demo.codeandchill.store/<nama>/`), catat bahasa desainnya, lalu ATM ke pekerjaan yang diminta.

## Aturan pakai

- Untuk pekerjaan desain web/aplikasi di sini, UTAMAKAN skill yang sudah terpasang: `taste-skill` (bangun situs perusahaan anti-slop, cek di browser nyata) dan `impeccable` (perintah critique/audit/polish/bolder, detektor slop).
- Layanan berbayar di atas hanya dipakai bila pengguna sudah mendaftar/memberi akses. Jangan pernah memasukkan kunci/API key ke file, chat, atau log.
- Katalog Code and Chill (bagian 4) adalah referensi ATM bahasa desain — gratis dipakai sebagai acuan visual; membeli templatenya butuh izin pengguna.
- Prinsip yang sama dengan aturan pemilik akun: jangan tampilan itu-itu saja / terlihat AI-generated — pakai referensi nyata, variasikan desain tiap pekerjaan.
