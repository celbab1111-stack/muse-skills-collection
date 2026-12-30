# Connector Jony Phone (live, tanpa debugging nirkabel)

Jalur live Jony (VM) <-> HP user lewat aplikasi **Jony Game Controller v3**
(`~/workspace/apk-baru/jony-game-controller/Jony-Game-Controller.apk`).

- **Tanpa** Debugging nirkabel, **tanpa** pairing ADB, **tanpa** kode
  pemasangan, **tanpa** cloud/akun. Aplikasi berdiri sendiri di HP
  (OCR Tesseract Indonesia+Inggris + otak layar live + penglihatan gerak).
- Connector = server HTTP lokal ber-token di HP, port **8765**, diakses
  dari VM lewat tunnel proxy CONNECT ke alamat Tailscale HP
  `100.108.173.4` (OPPO Reno11 F 5G). Alamat tunnel = host proxy runtime
  (`HTTPS_PROXY`) dengan port diganti **3130** — bukan `127.0.0.1:3130`
  (bug awal klien, diperbaiki 16 Des 18:0x WIB; klien kini menurunkan host
  tunnel dari `HTTPS_PROXY` otomatis). Token 10 karakter dibuat di HP,
  ditampilkan di aplikasi; user memberikannya di chat. Jangan simpan
  token di memory/file/log.
- Klien: `jony_phone.py` di folder ini.
  `jony_phone.py --token <TOKEN> ping|status|screen|screenshot <file>|command <perintah>`
- Endpoint: `GET /ping` (tanpa token), `GET /status`, `GET /screen`
  (keadaan layar + semua teks/OCR + posisi %), `GET /screenshot` (PNG),
  `POST /command` dengan isi: `start:SEMUA`, `start:TONTON_IKLAN`,
  `stop`, `back`, `home`, `tap:<x%>,<y%>`, `swipe:<x1>,<y1>,<x2>,<y2>`,
  `open:<package>`, `observe`.
- Pengaman tetap berlaku: tombol beli/bayar/wallet/withdraw/login tidak
  diketuk alat; perintah tap dari Jony hanya untuk tugas yang user minta.
- Syarat live: aplikasi terpasang, Aksesibilitas ON, Tailscale HP aktif.
  Bila connector tidak terjangkau, APK tetap bekerja mandiri di HP.

## Konsol remote debugging (v3.3, 16 Des 2026)
APK v3.3 = v3.1 (saring teks status sendiri, bug self-STOP) + v3.2
(perintah `wake`, bangun otomatis sebelum open/start/tap/swipe, layar
dijaga menyala selama tugas) + `/console`: halaman web disajikan server
HP sendiri — screenshot live, klik gambar=tap, seret=swipe, tombol
wake/home/back/start SEMUA/TONTON_IKLAN/stop, buka package, daftar
elemen layar bisa diklik, status+log. Buka dari perangkat tailnet:
`http://<ip-tailscale-hp>:8765/console?token=<token>`. CORS aktif.

## Kendali penuh v4.0 (16 Des 2026)
Perintah baru: `wake`, `lock`, `recents`, `notifications`,
`quicksettings`, `power`, `screenshot`, `volume:up|down|mute`,
`longpress:x,y,ms`, `doubletap:x,y`, `drag:x1,y1,x2,y2,ms`,
`pinch:in|out`, `scroll:up|down`, `type:<teks>`, `key:enter`,
`clipboard:set:<teks>`. Endpoint baru: `GET /apps` (daftar aplikasi
launcher), `GET /device` (model/Android/baterai/layar/kunci/ukuran),
`GET /shot.jpg` (screenshot kecil cepat untuk konsol). Konsol /console
diperbarui dengan semua tombol itu + kolom ketik + pemilih aplikasi.
Batas tetap: kunci PIN/pola/biometrik tidak bisa dibuka dari jauh.

## Kembali-ke-game otomatis v4.1 (16 Des 2026)
Bila ketukan >>/X iklan melempar ke link/download/Play Store
(`com.android.vending`)/browser/aplikasi asing lain: mesin HP dan loop
pengawas Muse sama-sama wajib langsung Back membuang jendela itu,
membuka paksa game target kembali ke depan, lalu melanjutkan main +
farming iklan tanpa berhenti atau menunggu user. Paket game dan paket
iklan bukan paket asing. Menunggu install v4.1 di HP + uji live.

## Inspeksi mendalam game — jony_inspect.py (16 Des 2026 20:22 WIB)
Alat sisi VM (tanpa ubah APK) untuk memahami cara bermain game apa pun
sebelum farming: ambil rangkaian sampel `/screen` (+ screenshot opsional),
klasifikasi jenis layar dan tiap kandidat tombol dengan konteks layar
(peran + aman/terlarang/hati-hati/info + keyakinan + alasan), simpulkan
loop permainan (main inti, buka iklan berhadiah, klaim, lanjut level,
jebakan keluar ke Play Store/web + cara kembali), simpan profil per
package ke `profiles/<package>.json` (format `jony-game-profile/1`,
termasuk urutan prioritas keputusan dan daftar belum-terverifikasi).
- Pasif (bawaan, tanpa ketukan):
  `jony_inspect.py --token XXX --game <package> --samples 8 --shots /tmp/shots --report /tmp/inspect.md`
  tambah `--open-game` untuk membuka game dari VM dulu.
- Uji ketuk aman: `--probe-safe [--max-probes 3]` — hanya kandidat
  terklasifikasi AMAN (buka iklan berhadiah/klaim/lanjut/tutup iklan),
  satu per satu, diverifikasi perubahan layarnya; berhenti bila ketukan
  tidak berpengaruh. Terlarang tidak pernah diketuk: Tukar/withdraw,
  beli/bayar, wallet, login, Install/Download/Play Now.
- Offline: `--fixture fixtures/fruit_slice_rush_peti.json` menganalisis
  layar tersimpan tanpa HP (profil ditandai `sumber_observasi: fixture`).
- Pelajaran Fruit Slice Rush yang dikunci di alat + tes: popup Peti
  Keberuntungan, tombol BUKA (konteks peti/hadiah) = pintu iklan
  berhadiah — iklan tidak muncul sendiri; LEVEL BERIKUTNYA = lanjut;
  Tukar/Tukarkan Sekarang/DANA = terlarang; angka koin/Rp = info saldo.
  BUKA tanpa konteks peti = hati-hati, tidak diketuk.
- Tes: `python3 -m unittest test_jony_inspect` (16 tes, fixture peti +
  jebakan CTA/login/wallet/package asing/iklan berjalan).
- `decide_next(profile, screen)` di modul yang sama = keputusan satu
  langkah untuk loop otak berikutnya (hanya mengusulkan ketukan aman,
  tunggu saat iklan berjalan, Back+buka game saat package asing).
- Batas jujur: inspeksi pasif membuktikan peta tombol dari layar yang
  teramati saja; durasi iklan, layar klaim, gerakan main inti, dan
  reward (saldo berubah) tetap perlu uji live `--probe-safe`/farming.

## Pelengkap antisipasi inspeksi (16 Des 2026 20:24 WIB)
- Perpustakaan pola layar umum game reward (`SCREEN_PATTERNS` +
  `fixtures/pola_layar_umum.json`, 14 fixture): menu, gameplay
  ketuk/sapuan/lempar (dari teks petunjuk), popup peti, popup hadiah,
  pintu iklan berhadiah frasa Indonesia/Inggris + ikon play ▶ dalam
  konteks hadiah, iklan berjalan + hitung mundur, endcard, klaim,
  level berikutnya, toko (tombol Toko di menu != sedang di toko),
  dialog keluar (Tidak/Batal aman, Ya hati-hati), dinding login,
  terlempar Play Store/web/app asing, memuat/macet, popup
  izin/notifikasi (Jangan izinkan aman, Izinkan = keputusan user).
- Tiap kesimpulan membawa skor keyakinan + `bukti` (frasa cocok,
  konteks, package, hasil ketukan). `decide_next` tidak mengetuk bila
  keyakinan layar <0,50 atau tombol <0,75 (`amati_lagi`); login =
  `berhenti_minta_user`, toko = `back`, memuat/iklan = `tunggu`.
  Tombol berisiko tidak pernah ditebak dalam keadaan apa pun.
- Pembelajaran: `catat_hasil_ketukan` mencatat sukses/gagal per
  package+layar ke `riwayat_ketukan` profil, menyesuaikan keyakinan
  (+0,03 sukses, −0,15 gagal; 2x gagal -> hati-hati). CLI menggabung
  profil lama secara bawaan (`--no-merge` untuk membuang), menyimpan
  `sidik_tata_letak` per jenis layar, dan menandai
  `perlu_inspeksi_ulang` bila kemiripan label layar baru <0,5 dari
  profil tersimpan. `deteksi_macet`: >=4 sampel identik
  memuat/tidak-dikenal = macet + tangga pemulihan.
- Laporan user: cara main, pintu iklan, klaim, tombol terlarang,
  jebakan & cara kembali, rencana farming, tombol+keyakinan+bukti,
  riwayat ketukan, belum-terverifikasi. JSON mentah mesin
  `{profil, observasi}` ke `profiles/<package>.raw.json`
  (atau `--json-out`).
- Tes kini 26/26 (`python3 -m unittest test_jony_inspect`): fixture
  peti Fruit Slice Rush + 14 pola umum + keputusan izin/keluar/login/
  toko/keyakinan-rendah + pembelajaran/gabung/tata-letak/macet/laporan.
  Semua offline; pola baru ini belum teruji live di HP.

## Chip otak skills gamer (16 Des 2026 20:28 WIB)
Perintah user "Isi juga chip otak skills gamer": pengetahuan bermain
game ditanam ke otak alat, bukan sekadar pola tombol.
- `gamer_brain.json` (format `jony-gamer-brain/1`) = basis pengetahuan
  terstruktur yang dibaca mesin: 14 genre/mekanik (lempar/timing,
  sapuan potong, ketuk/klik, idle/clicker, merge, puzzle, runner,
  tembak/aim, balap, strategi, RPG/farming, simulasi, kartu, trivia)
  masing-masing dengan frasa penanda layar, gerakan tepat (perintah
  connector + area aman + jeda), strategi, risiko; strategi progres
  (prioritas klaim/misi/energi, upgrade layak vs jebakan, mata uang,
  batas berhenti); ekonomi iklan berhadiah (pintu iklan + prioritas
  peti>ganda>harian>tonton>hidup kedua>roda, kapan layak, cara tutup,
  verifikasi dari saldo); manajemen risiko; pembelajaran adaptif;
  game dikenal (Fruit Slice Rush = lempar pisau `tap:50,65`, BUKA peti
  = pintu iklan, Tukar/DANA terlarang).
- `gamer_brain.py` = modulnya: `detect_mechanic` (genre dari bukti
  layar + keyakinan), `assess_reward_offer` (skor prioritas pintu
  iklan), `progression_advice`, `plan` (chip per profil),
  `gesture_command` (gerakan mekanik), `adapt` (belajar dari hasil:
  interval diperlambat saat gagal, pintu iklan terbukti membayar dari
  perubahan saldo).
- Integrasi: profil `jony_inspect.py` kini membawa `chip_gamer` +
  laporan bagian "Chip otak gamer"; `decide_next` mendahulukan pintu
  iklan bernilai tinggi (>=85: peti/gandakan) sebelum klaim biasa dan
  mengusulkan gerakan mekanik di layar gameplay; `catat_hasil_ketukan`
  menerima `saldo_berubah` dan mengadaptasi chip; gabung profil
  mempertahankan pembelajaran chip. `jony_brain.py` loop otak memakai
  `decide_action` (inspeksi + chip) dan memuat profil game: Fruit
  Slice Rush kini ketuk tengah lempar pisau, bukan sapuan membabi
  buta; gameplay aktif tidak lagi dianggap layar macet.
- Skill pendamping: `~/workspace/custom-skills/gamer-brain/SKILL.md`.
- Tes: `python3 -m unittest test_jony_inspect test_gamer_brain` =
  37 tes OK (26 inspeksi + 11 chip: fixture 6 genre di
  `fixtures/genre_gamer.json`, prioritas pintu iklan, gandakan sebelum
  klaim, loop otak ketuk BUKA bukan Tukar, adaptasi interval, pintu
  terbukti membayar, laporan chip). Semua offline; gerakan genre baru
  belum teruji live di HP, reward tetap hanya dari saldo berubah.

## Kendali terbukti v4.5 (17 Des 2026)
Kritik user: alat belum benar-benar bisa mengontrol HP seperti di web.
Bukti sesi V2030: Sweet Pets Match tidak bisa dibuka dari latar
belakang walau overlay aktif, screenshot kadang gambar lama/error
layar terproteksi, Sweet Car Escape iklan 5/5 klaim 0 saldo tetap 500.

Perbaikan:
- **Membuka aplikasi via trampoline**: `TrampolineActivity`
  transparan milik Jony dibuka lewat pengecualian sah BAL (izin
  overlay, atau notifikasi full-screen intent `USE_FULL_SCREEN_INTENT`),
  lalu trampoline membuka game dari latar depan dan menutup diri.
  Keputusan jalur di `ControlLogic.decideLaunch`; keberhasilan
  selalu diverifikasi dari package depan (maks 10 detik), kegagalan
  dilaporkan persis di status `launchReport` (jalur, package tetap,
  overlay/FSI aktif atau tidak).
- **Screenshot anti-basi**: bitmap punya timestamp; umur >2 detik
  ditolak untuk keputusan/OCR dan endpoint screenshot (404 +
  alasan + `bitmapAgeMs`), tidak ada lagi gambar lama disajikan
  sebagai layar sekarang. Rate-limit takeScreenshot dipertahankan.
  Cadangan MediaProjection: user menyetujui SEKALI lewat tombol 4
  di aplikasi (dialog sistem, tidak diam-diam); `ProjectionService`
  foreground service mediaProjection; token tidak persisten sesudah
  restart (aturan Android). Status: `bitmapAgeMs`, `bitmapFresh`,
  `projectionReady`, `screenshotError`.
- **Perintah terverifikasi**: respons `POST /command` kini
  `{ok, did, verified, verdict, packageBefore, packageAfter,
  screenChanged, running, bitmapAgeMs, raw}`. `ok=true` hanya bila
  bukti sebelum/sesudah membuktikan efeknya (open: package depan =
  target; start: running; stop: berhenti; tap/swipe/back/home:
  package atau isi layar berubah). Gestur terkirim tanpa perubahan
  layar = `ok:false, verified:false` dengan alasan.
- **Klaim sesudah iklan dicari sampai ketemu**: `huntClaimAfterAd`
  6 putaran pengamatan + klaim lanjutan; bila tidak ketemu, log
  menyebut teks layar terakhir dan kemungkinan hadiah otomatis /
  tombol bergambar, bukan berhenti di "klaim 0" tanpa penjelasan.
- Tes: DetectorTest 44 + BrainTest 14 + ControlLogicTest 23
  skenario OK; apksigner v2+v3; versionCode 14, versionName 4.5.
- Batas: trampoline/FSI/MediaProjection masih perlu uji live di
  V2030 sesudah user pasang v4.5 menimpa + nyalakan ulang
  Aksesibilitas; MediaProjection butuh persetujuan user di aplikasi.

## v5.0 — mata + pengendalian jarak jauh, sekali jadi (17 Des 2026)
Perintah user: alat super canggih mengontrol HP dan serba bisa,
jangan sedikit-sedikit upgrade; inti = MATA dan PENGENDALIAN
JARAK JAUH. versionCode 15, versionName 5.0, 8,4 MB,
apksigner v2+v3. Tes: DetectorTest + BrainTest lolos,
ControlLogicTest 23, SuperLogicTest 50 skenario OK.

MATA:
- Screenshot live segar anti-basi (>2 detik ditolak + alasan),
  cadangan MediaProjection persetujuan user sekali (tombol 4).
- OCR Tesseract Indonesia+Inggris offline, deteksi gerak/video,
  klasifikasi layar lengkap termasuk popup izin (ditolak, tidak
  pernah memberi izin) dan popup hadiah.
- Tombol bergambar tanpa teks: skor ikon X pojok dan ikon play
  dari grid kecerahan (`SuperLogic.xIconScore/playIconScore`,
  `Vision.closeIconScore/playIconScore`), tampil di `/screen`
  sebagai `closeIconRight/Left`, `playIconCenter`.
- Saldo terbaca otomatis (`SuperLogic.parseBalance`: konteks
  koin/poin/gold didahulukan, level/Rp maksimum diabaikan),
  `balance` + `mechanic` di status/screen, perintah `balance`.
- Status real-time: `/status` (versi, running, state, package,
  saldo, mekanik, baterai+charging, umur bitmap, error terakhir,
  launchReport, heartbeat/watchdog, laporan terakhir, log),
  `/screen`, `/screenshot`, `/shot.jpg`, `/log`, `/health`
  (skor izin 0..100 + izin yang kurang), `/apps`, `/device`.

PENGENDALIAN JARAK JAUH (semua terverifikasi, tidak ada ok kosong):
- Gestur: `tap`, `doubletap`, `longpress:x,y,ms`,
  `swipe:x1,y1,x2,y2[,ms]`, `drag`, `pinch:in|out[,x,y]`,
  `scroll:up|down|left|right`, `taptext:<label>` (menolak label
  terlarang/pemberi izin), `type:<teks>`, `key:enter|back|home|delete`,
  `clipboard:set:`, `wait:ms`.
- Sistem: `wake`, `lock`, `home`, `back`, `recents`,
  `notifications`, `quicksettings`, `power`, `screenshot`,
  `volume:up|down|mute`, `open:<package>` via trampoline
  terverifikasi package depan, `start:<mode>`, `stop`,
  `health`, `balance`, `report`, `observe`.
- Validasi perintah (`SuperLogic.validateCommand`): koordinat
  persen, durasi, mode, dan nama package diperiksa; perintah
  tidak sah ditolak dengan alasan, tidak dijalankan.
- Konsol `/console` = remote control sungguhan: layar live
  ±1,2 detik/bingkai, klik=tap, seret=swipe berdurasi,
  tahan=long-press, klik 2x=double-tap, tombol sistem lengkap,
  ketik+Enter+hapus, pemilih aplikasi, mulai/stop farming,
  meta saldo/mekanik/baterai/kesegaran gambar, dan verdict
  terverifikasi tiap perintah ditampilkan.

OTAK + FARMING:
- Keputusan prioritas `SuperLogic.decide`, mekanik genre
  `mechanicFor` (lempar, parkir, potong, match3, merge, runner,
  idle, tembak, balap), tangga pemulihan macet, penjaga aplikasi
  asing, pembelajaran posisi per game, multi-game berurutan.
- Farming komplit: buka game sendiri, main, pintu iklan
  (peti BUKA/tonton), tunggu iklan (min 12 detik + hitung mundur
  habis), tutup X, cari klaim 6 putaran, laporan akhir
  (`report`/`lastReport`) dengan saldo sebelum->sesudah;
  reward hanya dinyatakan masuk bila saldo naik.
- Antarmuka: daftar izin satu layar dengan tombol perbaikan
  tiap izin (1 Aksesibilitas, 2 overlay, 3 baterai,
  4 MediaProjection, 5 notifikasi), skor kesehatan di status,
  centang game, mulai/stop, log, diagnostik satu ketuk.
- Ketahanan: state bersama antar-instance, heartbeat+watchdog
  di status, wakelock selama tugas, bangun layar, error eksplisit.

Batas jujur: v5.0 belum diuji live di HP asli. Kriteria bukti
sukses: pasang menimpa (token tetap), Aksesibilitas ON ulang,
izin overlay+baterai+notifikasi aktif, lalu (1) `/ping` = 5.0,
(2) screenshot segar terbaca, (3) `open:<game>` terverifikasi
package depan = game, (4) tap/swipe terverifikasi berubah,
(5) farming selesai dengan laporan dan saldo berubah,
(6) `stop` terverifikasi berhenti. Kunci PIN/biometrik tetap
gerbang user; MediaProjection perlu persetujuan ulang sesudah
restart; konsol bukan video 60 fps.

## Protokol debugging jony-debug/1 — v5.1 (17 Des 2026)
Perintah user "Pasang juga protokol debugging": model kerja live
seperti Chrome DevTools Protocol untuk HP. Transport HTTP JSON
ber-token di atas connector yang ada (port 8765, Tailscale):
`POST /debug/<Domain>/<method>` body JSON datar (tanpa objek
bersarang), atau `GET` dengan query string. `GET /debug` = indeks
domain/metode. Respons `{ok, protocol, domain, method, result}`
atau `{ok:false, ..., error}` eksplisit — tidak ada ok kosong.
versionCode 16, versionName 5.1.

Domain (ala CDP):
- **Target**: `getTargets` (latar depan, target, game tercentang,
  daftar aplikasi), `getTargetInfo`, `activateTarget {package}`
  dan `createTarget {package}` = buka aplikasi via trampoline
  terverifikasi package depan, `closeTarget` = Home terverifikasi
  (aksesibilitas tidak bisa force-stop aplikasi lain).
- **Page**: `getState` (= /screen), `navigate {action:home|back|reload}`,
  `reload {package?}` buka ulang, `handleDialog {action}` hanya
  mengetuk tombol tolak/batal/tutup yang aman (popup izin/keluar),
  `startScreencast`/`screencastFrame`/`ackFrame {frameId}`/
  `stopScreencast`: frame JPEG base64 berurutan dengan frameId,
  timestamp, bitmapAgeMs, bitmapFresh, package, state,
  highlightNodeId; frame berikut menunggu ack (timeout ack 3 detik
  supaya klien mati tidak mengunci mata), `captureScreenshot`.
- **DOM**: `getDocument` pohon aksesibilitas lengkap + node OCR
  untuk game canvas (nodeId, parentId, depth, text, description,
  className, resourceId, package, clickable, enabled, focused,
  role, safety, bounds persen, center persen), `querySelector` /
  `querySelectorAll {text?, role?, safety?}`, `getNode {nodeId}`,
  `highlightNode {nodeId}` (konsol menggambar kotak 5 detik;
  frame screencast membawa highlightNodeId). Role: terlarang,
  pintu_iklan, klaim, tutup, lanjut_level, tolak_dialog, main,
  tombol, tombol_gambar, info, konteks_peti, wadah, status_alat.
  Safety: aman/hati-hati/terlarang/info; terlarang diperiksa
  pertama (Tukar/withdraw, beli/bayar, wallet, login,
  Install/Download/Play Now, memberi izin, STOP alat sendiri).
- **Runtime**: `evaluateDecision` klasifikasi layar + mekanik +
  saldo + keputusan satu langkah + alasan (TIDAK mengevaluasi kode
  arbitrer: parameter expression/script/code/function ditolak
  eksplisit), `getState` (= /status), `getConsoleLog` (= /log).
- **Input**: `dispatchTap/DoubleTap/LongPress {x,y,durationMs?}`,
  `dispatchSwipe/Drag {x1,y1,x2,y2,durationMs?}`,
  `dispatchPinch {direction,x?,y?}`, `dispatchScroll {direction}`,
  `dispatchKey {key:enter|back|home|delete|recents|notifications|
  quicksettings|power|lock|wake}`, `insertText {text}`,
  `tapText {text}` (label terlarang ditolak), `tapNode {nodeId}`
  (node terlarang ditolak sebelum gestur). Semua lewat command()
  terverifikasi sebelum/sesudah (verified/verdict/package).
- **Log** (alias **Network**): `getLog`, `getErrors`
  (screenshotError, bitmapAgeMs, launchReport, watchdogStale),
  `getHeartbeat`, `getReport`.
- **Emulation**: `getDevice`, `getMetrics` (ukuran, density,
  rotasi, orientasi, baterai), `setWake`, `setLocked {locked:true}`
  (membuka kunci = gerbang user, ditolak eksplisit).

Klien VM: `jony_phone.py --token XXX debug [Domain.method] ['{json}']`
(tanpa argumen = indeks), plus `health|apps|device|log`.
Loop otak `jony_brain.py` memakai protokol: DOM.getDocument +
Runtime.evaluateDecision untuk melihat, Input/Target/Page untuk
bertindak terverifikasi, fallback endpoint lama bila APK < v5.1.
Konsol /console memakai protokol: screencast+ack, DOM dengan
role/safety + highlight, Input dispatch, Runtime keputusan, Log.

Gerbang kualitas v5.1 (standar user "canggih tanpa eror dan bug"):
tes JVM Detector+Brain+ControlLogic 23+SuperLogic 50+
DebugProtocol 56 lolos; tes Python 45 lolos (inspeksi 26 + chip
11 + debug 8); uji server lokal mock (ConnectorServer asli +
host stub, `test/MockServerTest.java`) 37 lolos: semua domain,
token salah 401, parameter rusak/bersarang, metode asing,
tapText/tapNode terlarang, Runtime expression, screencast ack.
Bug lama dibuktikan tertutup oleh tes: instance terbelah (state
bersama statis + screencast/DOM snapshot statis), screenshot
basi/kosong (anti-basi 2 detik + error eksplisit), open diblokir
(trampoline + verifikasi package + launchReport), STOP tidak
sampai (state bersama + verifikasi stop), klaim tidak dicari
(huntClaim 6 putaran + penjelasan klaim 0). Build bersih,
apksigner v2+v3, tidak ada label versi lama di jalur tampil.
Belum terbukti: uji live di HP asli (pasang menimpa, Aksesibilitas
ON ulang, lalu ping 5.1, screencast frame segar+ack, DOM game,
Input terverifikasi, farming + saldo berubah, stop terverifikasi).

## v5.2 presisi — dari bukti log 22:26-22:27 WIB (17 Des 2026)
Log user membuktikan: klaim dicari 6 putaran di halaman privasi
iklan TikTok "Tentang iklan ini", OCR sampah kode hex
virtualNode (e11274, d4ca8e, 485860) terbaca sebagai teks,
tombol iklan terbaca "Iklan" di 4%,98% (navigasi bawah),
klaim 0, laporan saldo palsu 42250 -> 485860. versionCode 17,
versionName 5.2. Logika baru `PrecisionLogic` + tes regresi
`PrecisionLogicTest` 44 skenario persis dari log itu.

Perbaikan:
1. Popup peti langsung ketuk BUKA dari posisi OCR; konteks
   cadangan BUKA + LEVEL BERIKUTNYA + Rp/Maks/hadiah dikenali
   walau judul peti tidak terbaca. Tidak ada jelajah 56%,70%.
2. Jelajah buta 85%,85% dan semua posisi tebakan dihapus dari
   mesin komplit dan mode tonton. Pintu iklan hanya tombol
   terbaca/BUKA peti/ikon play. Area navigasi bawah y>95% dan
   status bar y<3% tidak pernah dianggap tombol iklan/klaim;
   label polos "Iklan"/"Ad"/"Watch" bukan pintu iklan.
3. Deteksi X diperkuat: label aksesibilitas "Close button"
   didahulukan, skor ikon gambar multi-skala di pojok 93%,7%
   dan 7%,7%, tutup segera sesudah syarat waktu (min 12 detik
   atau hitung mundur tuntas + endcard), polling 700ms.
4. Pembaca saldo ketat: hanya konteks koin/poin/gold/saldo di
   layar game target; angka Rp/Rp Maks, kode hex, angka polos,
   dan layar privasi ditolak. Ragu = tidak terbaca (-1),
   laporan memakai "?" bukan angka palsu.
5. Hitungan iklan hanya naik sesudah iklan benar-benar tayang
   (playing/countdown/endcard), durasi minimum/hitung mundur
   tuntas, dan ditutup/kembali ke game. Putaran menunggu/
   jelajah tidak terhitung.
6. Pencarian klaim: layar privasi iklan/browser/asing langsung
   Back/buka ulang game (maks 3 pemulihan), putaran pencarian
   tidak terpakai di sana. OCR sampah hex/virtualNode/
   notifikasi disaring dari kandidat, label, dan log.
7. Aplikasi chat/sistem/launcher/browser/toko/wallet tidak
   pernah dianggap game; mode tanpa centang menolak jalan bila
   aplikasi depan bukan game; game tercentang yang non-game
   dilewati dengan status penolakan.
8. Log ringkas bersih: teks layar disaring hex/virtualNode/
   notifikasi/navigasi, duplikat dibuang, maks ~280 karakter.

Gerbang kualitas v5.2: Detector+Brain lolos, ControlLogic 23,
SuperLogic 51, DebugProtocol 56, PrecisionLogic 44, mock
server lokal 37, Python 45; build bersih apksigner v2+v3,
versi 5.2 konsisten. Belum terbukti: uji live di HP asli
(pasang menimpa token tetap, Aksesibilitas ON ulang, lalu
buktikan peti BUKA presisi, tidak ada jelajah buta, X tertutup
cepat, saldo laporan benar, klaim tidak dicari di privasi).

## v5.4 — mode bot khusus dihapus (28 Des 2026)
Atas perintah user, mode bot Telegram khusus beserta UI, jadwal
otomatis, riwayat, dan logikanya dihapus total dari APK.
Preferensi lama mode itu dibersihkan otomatis saat aplikasi/
layanan jalan, jadi jadwal lama tidak akan pernah jalan lagi.
Semua fitur v5.2 presisi + protokol debugging jony-debug/1
tetap utuh. versionCode 19, versionName 5.4.
Audit v5.4 diterapkan: UI posisi cadangan tonton iklan yang mati
dihapus; penutup iklan pasif tidak menutup saat hitung mundur
jalan; klik berulang berhenti di popup peti/klaim/privasi/area
sistem; OCR pass kedua kontras terbalik untuk teks dekoratif/
diredupkan, duplikat digabung. Tes PrecisionLogic 52 skenario.
