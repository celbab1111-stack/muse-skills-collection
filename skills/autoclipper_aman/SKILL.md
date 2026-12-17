# Autoclipper Aman — Potong Video YouTube untuk Reels

## Pakai skill ini untuk apa

- Pakai skill ini hanya untuk rute berita, yaitu memotong satu pernyataan viral dari video sumber untuk Reels Facebook pemilik akun.

- Jangan pakai skill ini untuk repo GitHub, alat, atau aplikasi. Topik itu memakai motion original dari skill reels_production_rules, bukan potongan video sumber.

- Jangan pakai skill ini untuk potongan film, drama, atau tayangan berhak cipta lain. Skill ini untuk berita dan pernyataan publik yang memang dirutekan sebagai klip.

- Terima tautan saja dari pengguna. Pengguna tidak perlu mengunggah file atau tangkapan layar.

## Cek alat dulu

- Jalankan `~/workspace/...` sebelum mengunduh apa pun.

- Lanjutkan hanya bila hasilnya OK. Hasil itu berarti ffmpeg punya filter subtitles dan yt-dlp di `~/workspace/...` bisa jalan.

- Pakai yt-dlp dari venv clipper yang sudah ada. Jangan pasang paket baru dan jangan jalankan skrip pihak ketiga dari repo luar.

- Berhenti dan laporkan apa adanya bila cek alat gagal. Jangan cari jalan pintas dengan menginstal kode yang belum diperiksa.

## Unduh dan baca transkrip

- Unduh video dan subtitle otomatisnya dengan yt-dlp dari venv clipper ke folder kerja klip yang sedang dibuat di `~/workspace/...`.

- Simpan video dengan nama dari ID video. Nama dari ID menghindari masalah karakter khusus di judul.

- Jalankan `~/workspace/...` pada file VTT untuk mendapat teks bertanda waktu.

- Bila subtitle otomatis tidak ada, buat transkrip dengan alat transkrip yang sudah ada di venv clipper. Koreksi hasil transkrip secara manual melawan subtitle otomatis YouTube bila keduanya ada, karena nama orang dan istilah sering salah dengar.

- Baca transkrip bertanda waktu secara utuh sebelum memilih potongan. Jangan memilih dari judul atau potongan awal saja.

## Pilih momen dengan pengelompokan topik

- Kelompokkan transkrip menurut pergantian topik yang alami, bukan menurut potongan waktu yang mekanis.

- Tulis tiap kelompok dengan judul singkat, rentang waktu, ringkasan satu sampai dua kalimat, dan kata kunci.

- Usulkan kandidat momen yang berdiri sendiri sebagai pernyataan utuh. Kandidat yang baik memuat hook di kalimat pertama dan tidak butuh konteks panjang sebelumnya.

- Pilih satu kandidat untuk Reels harian, kecuali pengguna meminta lebih. Tampilkan pilihan dan alasannya sebelum memotong bila momennya tidak jelas.

- Atur batas awal di awal kalimat dan batas akhir di akhir kalimat yang utuh, dengan durasi akhir 30 sampai 60 detik. Geser batas ke akhir kalimat sebelum atau sesudahnya bila kalimat terakhir terlalu panjang.

- **Presisi potongan ala OpenShorts (ATM, pengguna 6 Des 2026):** potongan mereka terasa pas karena batasnya menempel ke kata pertama/terakhir, bukan ke jeda diam. Bila transkrip punya timestamp per kata (file `words-*.json` dari venv clipper), pakai itu untuk menempelkan batas awal tepat di kata pertama kalimat dan batas akhir tepat setelah kata terakhir kalimat (sisakan ekor napas ±0,3 dtk sebelum fade), bukan dari timestamp segmen yang longgar. Bila hanya ada timestamp segmen, rapatkan batas dengan silencedetect di sekitar titik potong.

## Potong dan rapikan

- Rakit klip final dalam SATU panggilan `~/workspace/...` (satu filtergraph, satu encode): kartu intro + segmen + kartu outro + watermark + subtitle. Jangan lagi merakit dengan skrip ffmpeg lepas per klip (pola lama `rakit_*.sh` di folder clipper).

- Skrip itu memotong segmen dengan `trim`/`atrim` + `setpts`/`asetpts` di dalam filtergraph, bukan dengan `-ss` sebelum `-i`, supaya audio dan video mulai di timeline yang sama persis. Gabungan intro-segmen-outro memakai filter `concat` dan semua audio di-resample ke 48000 Hz stereo sebelum digabung. Cara lama (concat demuxer + `-c copy`) dilarang: audio intro/outro 44100 Hz bertemu segmen 48000 Hz membuat suara segmen berjalan ±8,8% lebih lambat dan meleset sampai ±2,7 detik dari gerakan mulut di akhir klip 35 detik (terukur 6 Des 2026 pada klip Purbaya). Skrip juga memasang `-t` total sebagai pengaman agar input gambar `-loop 1` tidak membuat encode berjalan tanpa akhir.

- Berikan subtitle sebagai SRT dalam koordinat timeline SUMBER (timestamp asli video sumber). Skrip menggeser tiap event sebesar (durasi intro − titik potong aktual) dan membakarnya setelah concat, jadi subtitle pertama muncul tepat saat kata pertama diucapkan. Event panjang dipecah menjadi potongan maksimal 2 baris dengan durasi sebanding jumlah karakter, bukan dibagi rata, supaya teks mengikuti kecepatan bicara.

- **Sumber landscape (16:9): standar sekarang crop portrait 9:16 penuh mengikuti subjek** (keputusan yang disepakati 01:16 WIB — latar blur premium DIBATALKAN karena terlihat seperti hasil comotan/repost; yang dipakai kembali versi awal crop penuh, tetapi ruang kosongnya tidak boleh hitam). Pakai opsi `--crop W:H:X:Y` pada `clip_segment.py` dengan crop yang MENGECUALIKAN zona banner + subtitle bakar bawaan sumber: tinggi crop berhenti di atas zona banner/subtitle bakar itu, lebar disesuaikan rasio 9:16 (lebar = tinggi × 9/16, genap), posisi X mengikuti subjek/wajah, Y digeser ke atas semaksimal mungkin — sehingga video mengisi layar 1080×1920 penuh tanpa band hitam dan tanpa distorsi. Ukur posisi banner dan subtitle bakar dari frame sumber sebelum menentukan crop (jangan menebak), dan periksa frame hasil crop: wajah utuh, tidak ada banner/subtitle bawaan sumber yang ikut, tidak ada band hitam. Bila crop pengecualian banner berisiko memotong wajah, geser crop ke atas semaksimal mungkin dan laporkan risikonya. Mode `--blur-bg` tetap ada di skrip tetapi BUKAN standar — jangan dipakai kecuali pengguna meminta lagi secara eksplisit.

- **Sumber portrait:** crop portrait mengikuti subjek yang berbicara (opsi `--crop W:H:X:Y` sebelum scale) tetap dipakai bila sumber sudah portrait. Opsi `--band Y:H` (band hitam menutup banner) sekarang pilihan TERAKHIR, hanya bila banner/subtitle bakar sumber tidak bisa dikecualikan lewat crop tanpa memotong wajah.

- Tambahkan kartu judul pembuka dan kartu penutup pada tiap klip lewat opsi `--intro`/`--outro`. **Kartu di-generate baru tiap posting (aturan yang disepakati): jangan pakai desain yang sama terus — thumbnail harus menarik dan bervariasi.** Generate gambar portrait 9:16 via pipeline media dengan headline klip itu sendiri, gaya thumbnail viral (teks besar kontras, badge "VIRAL HARI INI"). **Kartu judul WAJIB menyertakan foto orang utama dalam berita (aturan yang disepakati): ekstrak frame paling jelas wajahnya dari video sumber (wajah besar, ekspresi kuat), jadikan referensi generate dengan instruksi wajah/foto tidak berubah dan tetap dikenali; foto menempati bagian bawah kartu, headline besar di atasnya. Bila sumber tidak punya frame wajah yang jelas (mis. narasi tanpa subjek), pakai kartu grafis tanpa foto.** Rotasikan gaya antarposting dan jangan ulangi gaya yang sama dua kali berturut-turut; jangan terjebak gaya formal/seremonial terus (catatan pemilik akun 6 Des 2026 pada kartu hijau zamrud-emas Prabowo: "bentuk thumbnailsnya formal banget... nanti diperkaya lagi") — perkaya variasi ke arah yang lebih berani/ramai (pop-art, dramatis, tabloid) sesuai karakter beritanya; contoh gaya yang sudah dibuat ada di `~/workspace/...` (contoh-merah.webp dramatis merah-hitam, contoh-biru.webp digital biru-cyan, contoh-kuning.webp pop-art kuning, contoh-thumbnail-foto-jokowi.webp foto orang + headline, contoh-penutup.webp outro follow) — buat variasi baru di luar itu juga boleh. Kartu penutup berisi ajakan follow @akunmu + sumber, gayanya mengikuti/menyesuaikan kartu judul posting itu. **Periksa ejaan teks pada kartu hasil generate sebelum dipakai** (AI kadang menyelipkan aksen/salah huruf); bila salah, generate ulang. Fade out 1 detik terakhir dipasang skrip pada outro (atau ekor segmen bila tanpa outro).

## Kata-kata pendukung (caption & teks pemancing)

Headline besar di kartu judul adalah penarik utama; kata-kata lain (sub-headline di kartu, baris pertama caption, pertanyaan penutup) harus membuat orang MAU menonton, bukan menggantikan videonya (aturan yang disepakati):

- **Jangan bocorkan akhir cerita di caption.** Caption yang menceritakan semua detail membuat orang tidak perlu menonton. Tulis pemancingnya saja: sebut kejanggalan/pertanyaannya, simpan "kenapa" dan "bagaimana"-nya untuk video. Contoh: bukan "tasnya sengaja dijatuhkan, uang Rp35 juta habis buat angsuran", tapi "polisi menemukan kejanggalan dari rekaman CCTV — dan pengakuannya berubah total".
- **Baris pertama caption = hook** satu kalimat pendek yang memancing rasa penasaran atau pro-kontra (pola yang terbukti jalan di akun ini: pernyataan tokoh yang diperdebatkan).
- **Sub-headline di kartu judul** (teks kecil di bawah headline besar) bersifat teaser, bukan ringkasan: potong di tengah informasi ("Uang Rp35 juta habis buat angsuran, pria di Samarinda bikin sandiwara" — berhenti sebelum cara terbongkarnya). Sub-headline ini bagian baku kartu judul (ditegaskan pengguna 6 Des 2026), contoh jadinya: `contoh-thumbnail-foto-jokowi-sub.webp`.
- **Pertanyaan penutup caption** harus memancing dua kubu (pro-kontra), bukan pertanyaan netral: beri dua pilihan sikap yang sama-sama bisa dibela, supaya kolom komentar hidup.
- Fakta tetap wajib benar dan sumber tetap disebut; yang dimainkan hanya urutan penyampaian — pemancing dulu, jawaban di video.

- Lewati bakar subtitle sepenuhnya bila video sumber sudah memuat teks kinetik besar di layar.

- Bila subtitle dibakar, gaya ASS-nya sudah baku di dalam skrip dan tidak boleh diubah per klip: PlayResX 1080 dan PlayResY 1920 (tanpa itu libass memakai resolusi bawaan kecil dan subtitle jadi raksasa terpotong), Alignment 2 (bawah-tengah), MarginV 340 sehingga tepi bawah teks ±340 px dari bawah layar — di atas area UI Facebook Reels (caption dan tombol) yang menutupi subtitle gaya lama MarginV 150. Teks putih tebal FontSize 46, kotak hitam semi-transparan BorderStyle 3, maksimal 2 baris.

- **Gaya subtitle ATM OpenShorts (pengguna 6 Des 2026, hasil uji openshorts.app):** potongan momen OpenShorts dinilai pas dan model subtitle kata-per-kata mereka dinilai keren, lalu pengguna minta di-ATM (Amati Tiru Modifikasi) — modelnya ditiru, bahasanya di-Indonesiakan. Pakai opsi `--kata` pada `clip_segment.py` bersama `--srt` (SRT tetap dalam koordinat timeline sumber dan sudah terjemahan/koreksi Bahasa Indonesia): skrip menulis file `.subs.ass` berisi potongan 3–4 kata, kata yang sedang diucapkan berwarna kuning, kata lain putih tebal FontSize 72 outline hitam, Alignment 2 MarginV 340 (zona aman sama), PlayResX/Y 1080/1920. Timing per kata diinterpolasi di dalam cue SRT sebanding panjang kata, jadi cue tetap sinkron dengan ucapan. Yang TIDAK ditiru dari OpenShorts: subtitle bilingual ID+EN bertumpuk (di uji 6 Des terlihat berantakan menabrak banner sumber), watermark mereka, dan crop lebar yang membiarkan banner sumber terlihat — modifikasi kita tetap crop pengecualian banner + watermark pill A + kartu judul/penutup. Terverifikasi 6 Des 2026 pada demo `~/workspace/...` (subtitle pertama tepat di 2,500 dtk = durasi intro). Gaya kotak lama (tanpa `--kata`) tetap tersedia bila pengguna meminta kembali.

- Tempatkan watermark gaya A pill badge di kanan atas sepanjang video: latar hitam semi-transparan membulat penuh, titik aksen kuning di kiri, teks FB: RIFKI DWI KURNIAWAN putih tebal di dalamnya, padding lega di semua sisi. Watermark harus terbaca di HP di background terang maupun gelap, dan tidak menutupi wajah subjek. Gaya ini dipilih pengguna pada 5 Desember 2026 menggantikan teks polos kecil sebelumnya.

## Periksa sebelum serahkan

- Ekstrak frame dari hasil akhir dan periksa watermark terbaca, teks tidak terpotong, dan subjek tidak keluar crop. Periksa juga subtitle duduk di zona aman (tepi bawahnya jauh dari bawah layar, tidak akan tertutup UI Reels). Pada crop standar sumber landscape, periksa wajah utuh, video mengisi layar penuh, tidak ada band hitam, dan tidak ada banner/subtitle bakar bawaan sumber yang ikut tampil. (Bila mode `--blur-bg` dipakai atas permintaan eksplisit pengguna, periksa subtitle terbaca jelas di atas latar blur dan wajah di frame depan utuh.)

- Periksa sinkronisasi secara numerik sebelum serahkan: `start_time` stream audio dan video hasil akhir sama-sama ±0, dan onset bicara (silencedetect) pada hasil akhir sama dengan onset di sumber dikurangi titik potong ditambah durasi intro, toleransi ±0,1 detik, dicek di awal DAN di akhir segmen (drift yang membesar ke akhir berarti ada yang salah). Event subtitle pertama pada file `.subs.srt` yang ditulis skrip harus sama dengan durasi intro bila kalimat pertama mulai tepat di titik potong.

- Periksa frame dari 3 detik terakhir dan pastikan gambar masih bergerak atau memudar, tidak beku dan tidak menggantung.

- Putar klip dari awal sampai akhir dan pastikan potongan mulai dan selesai di kalimat utuh, tanpa kata terpotong di tengah.

- Laporkan sumber video, rentang waktu yang dipotong, dan hal yang belum terverifikasi. Jangan klaim klip sudah tayang sebelum ada receipt posting.

- Posting hanya ke profil pribadi pemilik akun dan sampaikan apa adanya bahwa tiap posting tetap butuh satu ketukan kartu persetujuan.

## Available connectors

- [Facebook](/opt/hatch/connectors/facebook_cli/CONNECTOR.md) for posting the finished clip as a Reel to the personal profile.

- [GitHub](/opt/hatch/connectors/github/CONNECTOR.md) for verifying a repo when the topic is a repo, which routes away from this skill.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.
