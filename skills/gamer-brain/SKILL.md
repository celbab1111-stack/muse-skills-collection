---
name: gamer-brain
description: Chip otak skills gamer untuk alat Jony — pengetahuan bermain game (genre/mekanik, gerakan, strategi progres, ekonomi iklan berhadiah, risiko, pembelajaran adaptif) yang ditanam sebagai basis data terstruktur + modul, dipakai inspeksi dan loop otak HP. Pakai saat memainkan/memfarming game apa pun di HP user, menilai pintu iklan berhadiah, memilih gerakan gameplay, atau mengajarkan game baru ke alat.
---

# Gamer Brain — chip otak skills gamer

Sumber kebenaran yang dibaca mesin (bukan dokumen lepas):
- Basis pengetahuan: `~/workspace/custom-connectors/custom.jony-phone/gamer_brain.json`
  (format `jony-gamer-brain/1`)
- Modul: `gamer_brain.py` di folder yang sama
  (`detect_mechanic`, `assess_reward_offer`, `progression_advice`,
  `plan`, `gesture_command`, `adapt`)
- Terintegrasi: `jony_inspect.py` (profil game membawa `chip_gamer`,
  laporan bagian "Chip otak gamer", `decide_next` mengusulkan gerakan
  mekanik + mendahulukan pintu iklan bernilai tinggi) dan
  `jony_brain.py` (loop otak memakai `decide_action` = inspeksi + chip).
- Tes: `python3 -m unittest test_jony_inspect test_gamer_brain`
  di folder connector (37 tes per 16 Des 2026).

Mengubah perilaku alat = mengubah `gamer_brain.json` (tambah genre,
penanda, gerakan, game dikenal) lalu jalankan tes. Skill ini ringkasan
untuk agen; jangan duplikasi isinya ke tempat lain.

## Isi chip

- **Genre & mekanik** (14): lempar/timing, sapuan potong, ketuk/klik,
  idle/clicker, merge, puzzle/match-3, runner, tembak/aim, balap,
  strategi, RPG/farming, simulasi, kartu, trivia. Tiap genre: frasa
  penanda di layar, gerakan tepat (perintah connector + area aman +
  jeda), strategi, risiko. Contoh kunci: lempar pisau = ketuk tengah
  `tap:50,65` jeda 650 ms (bukan sapuan); sapuan potong = diagonal
  tengah; runner = timing, latensi jarak jauh diakui sulit.
- **Strategi progres**: klaim yang akan hangus dulu (harian/offline/
  peti gratis) -> misi harian termurah -> energi sebelum penuh ->
  zona farming reward/menit terbaik yang aman -> pintu iklan bernilai
  tertinggi -> upgrade yang membuka zona/menaikkan penghasilan
  terukur. Jebakan: kosmetik premium, paket diskon berbayar, gacha,
  percepat timer pendek dengan permata. Bedakan koin game vs mata
  uang premium vs saldo Tukar.
- **Ekonomi iklan berhadiah**: pintu iklan (popup peti BUKA,
  gandakan hadiah, tonton iklan, roda, daily reward, hidup kedua,
  peti gratis) dengan prioritas peti sesudah level > ganda hadiah
  besar > harian > tonton koin/energi > hidup kedua > roda. Layak
  bila nilai terlihat dan mengalahkan hasil main selama durasi iklan.
  Tutup iklan: tunggu hitung mundur habis + min 12 dtk, ketuk X pojok,
  tidak pernah CTA Install/Download/Play Now. Reward hanya dari
  saldo berubah.
- **Manajemen risiko**: terlarang selalu Tukar/withdraw, beli/bayar,
  wallet, login, Install/Download/Play Now, memberi izin, konfirmasi
  keluar saat farming, PvP tanpa perintah user. Terlempar ke Play
  Store/web: Back -> buka paksa game -> lanjut. Kematian mengurangi
  EXP = farming zona aman + regen. Anti-cheat: tempo manusiawi,
  berhenti bila diperingatkan.
- **Pembelajaran adaptif** per game di profil `chip_gamer.pembelajaran`:
  gerakan sukses/gagal, faktor interval (gagal -> diperlambat maks 2x),
  pintu iklan terbukti membayar vs tidak (dari perubahan saldo),
  keyakinan mekanik naik/turun. Gagal berulang = inspeksi ulang,
  bukan pengulangan membabi buta.
- **Game dikenal**: Fruit Slice Rush (`com.fruit.slicerush`) =
  lempar_timing, `tap:50,65`, popup Peti Keberuntungan tombol BUKA =
  pintu iklan (iklan tidak muncul sendiri), LEVEL BERIKUTNYA = lanjut,
  Tukar/Tukarkan Sekarang/DANA terlarang.

## Alur memakai untuk game baru

1. Inspeksi pasif dulu (`jony_inspect.py --samples 8 --shots ...`):
   profil + `chip_gamer` menyimpulkan mekanik/gerakan/strategi.
2. Baca bagian belum-terverifikasi; mekanik tidak terdeteksi =
   amati layar gameplay lain, jangan tebak gerakan.
3. `--probe-safe` uji ketuk aman; catat saldo sebelum/sesudah pintu
   iklan (`catat_hasil_ketukan(..., saldo_berubah=...)`).
4. Farming via loop otak `jony_brain.py` (memuat profil + chip) atau
   mesin HP; satu HP satu sesi kendali.
5. Game terbukti polanya -> tambahkan ke `game_dikenal` di
   `gamer_brain.json` + fixture tes genre, jalankan seluruh tes.

## Batas jujur

Chip terbukti offline (fixture genre + tes). Gerakan per genre belum
teruji live di HP selain yang sudah terbukti sebelumnya; merge/puzzle/
aim tanpa pembacaan posisi benda yang andal sengaja konservatif
(amati dulu). Reward tetap hanya dari saldo berubah, bukan dari chip.
