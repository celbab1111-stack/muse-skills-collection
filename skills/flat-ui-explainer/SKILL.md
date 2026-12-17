# Flat UI Explainer — video berita portrait gaya UI datar

Skill ini membuat video berita/story vertikal 9:16 (30–60 detik, 4–6
scene) dengan gaya **flat UI explainer** — gaya reel IG effendidik
"Instagram Agent Skill" (6 Nov 2026, ~65 detik). Semuanya grafis 2D
datar yang dirender dari kode Remotion: tanpa 3D, tanpa partikel, tanpa
video AI berbayar.

## Ciri gaya (wajib dipertahankan)

- **Latar:** navy gelap `#0A1B30` + grid blueprint samar
  (garis `rgba(156,200,240,0.07)`, kotak 56px).
- **Tipografi:** raksasa, extra-bold (900), putih; SATU kata aksen
  italic biru muda `#9CC8F0`. Kicker caps kecil monospace + kode
  (mis. `/LEAN-648`).
- **Kartu UI terang** (`#F2F5F8`, teks gelap): jendela aplikasi / profil
  / chat, dengan header 3 dot (merah, kuning, hijau). Gestur khas:
  teks di-highlight biru + kursor berkedip (drag-select).
- **Gauge/counter animasi:** angka besar naik dengan ease-out cubic;
  gauge bar mengisi ke nilai persen (mis. 100%).
- **Radar/sonar:** lingkaran konsentris + tick + sapuan berputar.
- **Perangkat navigasi:** progress bar tipis di paling atas (terisi
  sepanjang video) + header tetap (pill kiri, micro-label monospace
  kanan, progress dots di bawahnya, dot aktif memanjang) + tracker
  pill di bawah (satu pill per adegan, terisi biru dari kiri ke kanan).
- **Transisi:** hard cut antar scene — tanpa crossfade. Di dalam scene,
  elemen muncul dengan pop snappy 0,3–0,6 detik (spring damping 18,
  stiffness 220), lalu menetap.
- **Tempo:** satu ide per scene, 7–10 detik per scene, digerakkan narasi.

## Jangan dipakai untuk

- Animasi karakter/kartun — itu ranah skill `bang-motion`.
- Diorama voxel 3D — itu komposisi `QuantumDioramaV2` di proyek yang sama.
- Video AI (Kling/Veo/Sora/Higgsfield) — berbayar dan terblokir wilayah;
  jangan pernah dipakai di sini.

## Verifikasi fakta dulu

- Buka sumber asli berita dan salin angka persis dari sumber; jangan
  mengarang angka. Untuk repo GitHub, cek lewat konektor GitHub
  (bintang, lisensi, commit terakhir).
- Tulis angka yang tidak terverifikasi = buang dari video.
- Bila narasi di job sudah disiapkan, verifikasi ulang angka/nama/
  tanggalnya ke tautan sumber sebelum render; catat perbaikan saat
  menyerahkan.

## Cara memakai template

Proyek: `~/workspace/...` (Remotion).
Template: `src/FlatUITemplate.tsx` — komponen `FlatUIVideo` +
tipe `FlatSceneSpec` + contoh `KUANTUM_FLAT_SCENES`.

1. **Tulis scenes array** bertipe `FlatSceneSpec[]` — satu objek per
   adegan, layout sejajar dengan template lama:
   - `hero`: kicker, code, title, accent (kata italic biru), subtitle,
     note, cardTitle + cardLines + cardHighlight (kartu repo/UI).
   - `bignumber`: kicker, code, number (counter naik), headline,
     chips, sub, gaugeLabel + gaugeValue (0–100).
   - `split`: kicker, code, number, headline, sub, cardTitle +
     cardLines (kartu di kolom kanan).
   - `quote`: kicker, code, quote, sub, radarLabel (radar di kanan).
   - `closing`: kicker, code, url, sources.
   - Semua layout wajib punya `label` (teks pill tracker, mis. HOOK /
     BUKTI / ANGKA / MAKNA / SUMBER), `audio` (file di `public/`), dan
     `dur` (detik, = durasi narasi + buffer ~0,5–0,8 dtk).
2. **Buat wrapper** mengikuti `QuantumFlatUI` di file yang sama:
   `<FlatUIVideo scenes={...} brand="..." microLabel="..." />`.
   `brand` = isi pill header kiri (mis. KUANTUM); `microLabel` =
   label monospace kanan atas (mis. "CERITA AI • 2026-11-08").
3. **Daftarkan komposisi** di `src/Root.tsx`: `720x1280`, `30fps`,
   `durationInFrames = total detik × 30`. Jangan hapus komposisi
   yang sudah ada (QuantumNews, QuantumDioramaV2, dst.).
4. **Narasi:** satu file audio per adegan di `public/`, suara
   `vg_id_m22` (`/opt/hatch/bin/tts speak --language id --voice
   avocado_v2:vg_id_m22`). Musik latar `public/musik.mp3` sudah
   dipakai template (volume 0.12) — jangan tambah musik lain kecuali
   diminta. Panjang adegan disesuaikan dengan durasi narasi.
5. **Render:** dari folder proyek,
   `npx remotion render <CompositionId> <output.mp4> --concurrency=4`.
   Untuk job dashboard: simpan ke
   `~/workspace/...`.

## Periksa sebelum menyerahkan

- Ekstrak frame tiap ~4 detik (montage) + 2–3 frame ukuran penuh:
  tiap angka di layar cocok dengan sumber, teks tidak terpotong,
  header/tracker/progress bar tampil, gauge mencapai nilai akhirnya,
  counter mencapai angka target.
- Cek audio per segmen adegan (volumedetect): narasi hadir di semua
  adegan, tidak ada adegan diam/beku.
- Gerakan dinilai dari frame + kode easing (bukan tontonan real-time)
  — katakan itu dengan jujur bila ditanya; bila user menonton langsung
  dan geraknya terasa kaku, perbaiki easing/timing-nya.
- Laporkan jujur apa yang belum sempurna (mis. ruang kosong vertikal,
  radar yang halus, kartu judul di awal adegan).

## Referensi gaya

- Reel referensi: https://www.instagram.com/reel/DfbA2sGgyjX/
  (effendidik, "Instagram Agent Skill", 6 Nov 2026)
- Contoh jadi: `~/workspace/...`
  (56 dtk, komposisi `QuantumFlatUI`)
