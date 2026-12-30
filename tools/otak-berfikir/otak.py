#!/usr/bin/env python3
"""otak-berfikir: otak berfikir umum untuk SEMUA masalah (perintah user 30 Des 12:40 WIB).
Deep search + deep analysis + agent problem resolver untuk tugas apa pun:
game, bot Telegram, situs, aplikasi HP, API, jadwal, dokumen, penghasilan.

Fungsi:
1. analisa <masalah>  — bedah akar masalah, opsi siasat sah diurut nilai/risiko/waktu,
   keputusan langkah berikutnya. Basis pengetahuan dari kendala nyata pr.social.
2. deepsearch <topik> — susun rencana pencarian mendalam: pertanyaan riset,
   kueri berlapis (resmi, pengalaman pengguna, risiko), kriteria bukti,
   dan aturan keputusan. Eksekusi pencarian dilakukan agen lewat browser.search /
   browser.deep_research memakai rencana ini.
3. catat <keputusan>  — simpan keputusan + alasannya ke log persisten.
4. riwayat            — tampilkan keputusan terakhir.

Aturan tetap: hanya siasat sah. Tanpa hack menembus cooldown/slot,
tanpa bukti palsu, tanpa deposit/akun baru tanpa persetujuan user.
"""
import json, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

WIB = timezone(timedelta(hours=7))
ROOT = Path(__file__).parent
LOG = ROOT / "state" / "keputusan.jsonl"

# Basis pengetahuan kendala nyata: kata kunci -> (akar, opsi[(siasat, nilai, risiko, waktu)], keputusan)
KB = [
    (["slot habis", "all places", "places are taken"],
     "Kuota tugas pengiklan habis di server walau daftar menampilkan sisa; angka daftar tidak real-time.",
     [("Tandai nama, lanjut tugas berikutnya termahal, coba lagi run berikut", "tinggi", "nol", "seketika"),
      ("Refresh daftar + urut Newest untuk tugas segar yang slotnya belum diambil", "sedang", "nol", "1 menit"),
      ("Alihkan sisa waktu run ke jaringan lain yang slotnya hidup", "tinggi", "nol", "seketika")],
     "Jangan ulang nama yang sama dalam satu run; slot terisi ulang antar-run."),
    (["try again later", "cooldown instagram", "instagram dibatasi"],
     "Instagram membatasi aksi follow beruntun dari satu akun; memaksa memperpanjang batas.",
     [("Berhenti Instagram seketika, cooldown 6 jam, alihkan jaringan lain", "tinggi", "nol", "seketika"),
      ("Sesudah bebas batch maks 10/run dengan jeda antar-follow", "tinggi", "rendah", "run berikut")],
     "Cooldown dihormati penuh; batch kecil sesudahnya terbukti aman 30 Des."),
    (["10 follow", "batas jam tiktok", "come back in"],
     "Batas situs pr.social 10 follow TikTok per jam per akun.",
     [("Tunggu di run yang sama sambil kerjakan jaringan lain, lanjut sesudah bebas", "tinggi", "nol", "≤1 jam"),
      ("Isi jeda dengan Like TikTok dan MAX manual bukti VM", "sedang", "nol", "seketika")],
     "Jeda dipakai produktif, bukan mengakhiri run."),
    (["like rejected", "likes hidden", "like ditolak"],
     "Pemeriksa pr.social tidak melihat like: likes tersembunyi, atau like belum terindeks saat Check.",
     [("Pastikan Liked videos = Everyone di aplikasi TikTok, lalu uji 1 Like", "tinggi", "nol", "5 menit"),
      ("Beri jeda sebelum Check agar like terindeks", "sedang", "nol", "2-3 menit"),
      ("Catat pola Rejected per nama/nominal, laporkan dengan angka", "sedang", "nol", "tiap run")],
     "Likes sudah publik 30 Des 06:17 WIB; Like tetap dikerjakan dan polanya dicatat."),
    (["403", "x.com"],
     "x.com menolak cloud browser (403); VM memuat x.com tetapi login Google mentok password.",
     [("Hanya tugas X cek otomatis tanpa membuka x.com", "sedang", "nol", "seketika"),
      ("Login X di HP user untuk follow bernilai besar", "tinggi", "rendah", "tangan user"),
      ("Lewati X, alihkan waktu ke MAX/TikTok/Instagram", "tinggi", "nol", "seketika")],
     "X bukan jalur utama sampai ada login HP; jangan buka x.com berulang di cloud."),
    (["premium manual", "binance", "trust wallet", "coinmarketcap", "aplikasi baru"],
     "Premium termahal mensyaratkan akun/aplikasi layanan lain + screenshot manual.",
     [("Laporkan isi persis + nominal, minta keputusan user soal akun", "tinggi", "nol", "seketika"),
      ("Bila user setuju akun: daftar Google tersimpan, kerjakan manual bukti asli", "tinggi", "sedang", "30 menit")],
     "Tanpa persetujuan user yang menamai akun, Premium manual dilewati."),
    (["screenshot was not sent", "submit error", "something went wrong"],
     "Server pr.social gagal menerima upload screenshot sesaat; file bukti tetap valid.",
     [("Send again sekali, muat ulang modal, upload ulang file yang sama", "tinggi", "nol", "2 menit"),
      ("Batalkan agar tidak mengunci jaringan lain, Start ulang tugas yang sama", "tinggi", "nol", "5 menit")],
     "Terbukti berhasil 30 Des: batal lalu Start ulang, submit Paid."),
    (["captcha", "slider", "verifikasi robot"],
     "TikTok/MAX menampilkan tantangan bot pada sesi otomatis.",
     [("Selesaikan termasuk opsi audio", "tinggi", "rendah", "2 menit"),
      ("Gagal 2x: catat, lanjut jaringan lain, coba lagi run berikut", "sedang", "nol", "seketika")],
     "Audio terbukti lolos berulang di TikTok cloud."),
    (["login hilang", "logout", "sesi hilang"],
     "Sesi cloud/VM kedaluwarsa atau terputus.",
     [("Login ulang Google tersimpan dulu, lalu X; password/OTP kartu aman", "tinggi", "rendah", "5 menit"),
      ("MAX logout: QR segar dari alat VM, user scan ≤2 menit", "tinggi", "rendah", "tangan user"),
      ("Keepalive tiap run + penjaga sesi mencatat login/logout", "tinggi", "nol", "tiap run")],
     "Jangan tebak password, jangan login beruntun."),
    (["relay mati", "mini app kosong", "telegram web kosong"],
     "Relay proxy VM 127.0.0.1:8888 mati sehingga browser VM tidak tembus internet.",
     [("toolkit.py fix-relay lalu verifikasi example.com 200 OK", "tinggi", "nol", "1 menit")],
     "Port terbuka belum cukup; wajib uji HTTP 200."),
    (["alat vm macet", "telegram_proof macet", "tanpa file"],
     "Alat bukti VM menunggu profil/halaman yang tidak kunjung siap.",
     [("Hentikan sesudah ±5 menit tanpa file, batalkan tugas agar tidak mengunci", "tinggi", "nol", "5 menit"),
      ("Coba lagi run berikut; jangan submit tanpa bukti asli", "sedang", "nol", "run berikut")],
     "Bukti asli adalah syarat mutlak submit manual."),
    (["reward tidak masuk", "poin tidak bertambah", "tidak terkredit", "saldo tidak berubah"],
     "Aksi selesai tetapi verifikasi platform belum/tidak mengkreditkan: jeda indeks, syarat tersembunyi, atau aksi tidak tercatat server.",
     [("Verifikasi saldo sebelum-sesudah dengan angka persis, tunggu jeda indeks lalu cek ulang", "tinggi", "nol", "5-30 menit"),
      ("Baca syarat tugas persis: durasi, urutan, akun yang dipakai, bukti yang diminta", "tinggi", "nol", "5 menit"),
      ("Ulangi satu kali bersih sesuai syarat, catat jam + bukti", "sedang", "rendah", "10 menit")],
     "Jangan ulangi membabi buta; satu uji bersih terukur menentukan akar."),
    (["api key", "429", "rate limit", "kuota habis", "quota"],
     "Batas laju/kuota penyedia API tercapai atau kunci tidak diterima.",
     [("Baca pesan error persis + jam bebasnya, alihkan ke penyedia/model cadangan router", "tinggi", "nol", "seketika"),
      ("Kurangi laju, antrekan, cache hasil yang sama", "sedang", "nol", "seketika"),
      ("Klaim kunci gratis baru satu per satu tanpa modal/OTP HP bila disetujui", "sedang", "rendah", "30 menit")],
     "Berhenti ke penyedia yang membatasi; jangan putar kunci mengakali batas."),
    (["aplikasi crash", "force close", "tidak bisa dibuka", "macet di loading", "booting"],
     "Aplikasi/proses gagal start: data korup, versi tidak cocok, sumber daya habis, atau layanan latar mati.",
     [("Cek log/error persis + RAM/disk, restart bersih satu kali", "tinggi", "nol", "5 menit"),
      ("Perbarui/timpa versi terbaru tanpa hapus data", "sedang", "rendah", "15 menit"),
      ("Jalur alternatif: web/cloud/perangkat lain sambil akar diperbaiki", "tinggi", "nol", "seketika")],
     "Satu perubahan tiap percobaan agar penyebab ketahuan."),
    (["jadwal tidak jalan", "cron mati", "tidak ada laporan", "run berhenti"],
     "Jadwal/run berhenti: kuota run habis, antrean menumpuk, proses mati, atau VM restart.",
     [("Cek status jadwal + run terakhir + kuota harian sebelum menyimpulkan", "tinggi", "nol", "2 menit"),
      ("Gabungkan tugas ke run yang sudah ada bila kuota penuh, jangan tambah jadwal", "tinggi", "nol", "10 menit"),
      ("Penjaga pemulihan: timer cek berkala + nyalakan ulang layanan mati", "sedang", "nol", "30 menit")],
     "Jadwal bukan bukti eksekusi; verifikasi hasil run terakhir."),
    (["hp tidak terhubung", "device offline", "tailscale", "aksesibilitas mati"],
     "Jalur kendali HP putus: jaringan, izin aksesibilitas/overlay, atau aplikasi konektor mati.",
     [("Cek HP menyala, Tailscale aktif, aksesibilitas + overlay hidup, lalu uji ping", "tinggi", "nol", "5 menit"),
      ("Buktikan kendali dengan perubahan layar + saldo/reward di HP asli", "tinggi", "rendah", "10 menit")],
     "Terpasang bukan terbukti; jangan klaim kendali tanpa bukti HP asli."),
    (["akun dibatasi", "suspended", "banned", "akun dikunci", "verifikasi identitas"],
     "Platform membatasi akun: pola aksi, login baru, atau syarat identitas.",
     [("Berhenti aksi pemicu, baca pesan persis + jalur banding resmi", "tinggi", "nol", "seketika"),
      ("Banding lewat jalur resmi dengan data asli user; jangan buat akun pengganti mengakali", "sedang", "rendah", "tangan user")],
     "Keputusan identitas/banding adalah gerbang user."),
    (["pembayaran gagal", "withdraw", "payout", "saldo minimum"],
     "Syarat payout belum terpenuhi atau jalur pembayaran belum terverifikasi.",
     [("Verifikasi minimum, fee, jaringan, alamat tujuan dari halaman live", "tinggi", "nol", "5 menit"),
      ("Uji jumlah terkecil hanya sesudah persetujuan user yang menamai jumlah+alamat", "tinggi", "sedang", "tangan user")],
     "Uang asli selalu gerbang persetujuan tersendiri."),
    (["file tidak bisa dibuka", "format", "korup", "ekstensi"],
     "Format/versi file tidak cocok dengan alat pembuka, atau file rusak sebagian.",
     [("Identifikasi format asli dari isi file, bukan ekstensi", "tinggi", "nol", "2 menit"),
      ("Konversi dengan alat yang tepat, simpan asli + hasil terpisah", "tinggi", "nol", "10 menit")],
     "Jangan timpa file asli sebelum hasil terverifikasi."),

]

def cocok(teks):
    t = teks.lower()
    for kunci, akar, opsi, keputusan in KB:
        if any(k in t for k in kunci):
            return akar, opsi, keputusan
    return None

def analisa(masalah):
    print(f"MASALAH: {masalah}\n")
    hasil = cocok(masalah)
    if hasil:
        akar, opsi, keputusan = hasil
        print(f"AKAR MASALAH: {akar}\n")
        print("OPSI SIASAT SAH (urut nilai):")
        for i, (s, n, r, w) in enumerate(opsi, 1):
            print(f"  {i}. {s}  [nilai {n}, risiko {r}, waktu {w}]")
        print(f"\nKEPUTUSAN: {keputusan}")
    else:
        print("Belum ada di basis pengetahuan. Kerangka berfikir:")
        print("  1. Apa persis pesan/keadaan di layar? Catat kata persisnya.")
        print("  2. Ini batas situs, batas jaringan sosial, sesi/login, atau alat VM?")
        print("  3. Siasat sah apa yang belum dicoba? Urut nilai tertinggi, risiko terendah.")
        print("  4. Perlu deep search? Jalankan: think.py deepsearch \"<topik>\"")
        print("  5. Keputusan + hasil dicatat: think.py catat \"<keputusan>\"")
    print("\nBATAS TETAP: tanpa hack cooldown/slot, bukti palsu, deposit, akun baru tanpa persetujuan.")

def deepsearch(topik):
    print(f"RENCANA DEEP SEARCH: {topik}\n")
    print("PERTANYAAN RISET:")
    print(f"  1. Apa aturan resmi terbaru soal: {topik}?")
    print(f"  2. Bagaimana pengalaman pengguna lain menghadapi: {topik}?")
    print(f"  3. Apa risiko akun/saldo dari tiap jalan keluar: {topik}?")
    print(f"  4. Jalan sah tercepat yang terbukti membayar, bukan sekadar poin?\n")
    print("KUERI BERLAPIS (jalankan browser.search, lalu browser.deep_research bila perlu):")
    for q in [f"{topik} official rules 2026",
              f"{topik} pengalaman pengguna Indonesia",
              f"{topik} risiko banned suspended account",
              f"{topik} withdraw terbukti membayar",
              f"site:pr.social {topik}"]:
        print(f"  - {q}")
    print("\nKRITERIA BUKTI: sumber resmi > pengalaman bertanggal > klaim tanpa bukti.")
    print("Angka reward hanya dipercaya bila ada bukti withdraw/saldo, bukan poin.")
    print("KEPUTUSAN dicatat: think.py catat \"<hasil + keputusan>\"")

SKOR = {"tinggi": 3, "sedang": 2, "rendah": 1, "nol": 0}

def deepanalysis(masalah):
    """Deep analysis: hipotesis, bukti pendukung/penyangkal, matriks keputusan berskor."""
    print(f"DEEP ANALYSIS: {masalah}\n")
    hasil = cocok(masalah)
    if hasil:
        akar, opsi, keputusan = hasil
        print(f"HIPOTESIS AKAR: {akar}")
        print("UJI HIPOTESIS: cocokkan pesan persis di layar dengan akar di atas;")
        print("bila pesan berbeda, hipotesis gugur — jalankan deepsearch.\n")
        print("MATRIKS KEPUTUSAN (skor = nilai*2 - risiko, tertinggi dikerjakan dulu):")
        dinilai = sorted(opsi, key=lambda o: -(SKOR[o[1]] * 2 - SKOR[o[2]]))
        for s, n, r, w in dinilai:
            print(f"  skor {SKOR[n]*2-SKOR[r]:+d}  {s}  [nilai {n}, risiko {r}, waktu {w}]")
        print(f"\nKEPUTUSAN AKHIR: {keputusan}")
        print("VERIFIKASI: sesudah tindakan, cek saldo/My Tasks berubah sesuai harapan;")
        print("catat hasil: think.py belajar \"<siasat>\" berhasil|gagal")
    else:
        print("Hipotesis belum ada di basis pengetahuan. Langkah deep analysis:")
        print("  1. Kumpulkan bukti: pesan persis, jam, jaringan, nominal, langkah terakhir.")
        print("  2. Buat 3 hipotesis penyebab: batas situs / batas jaringan / sesi-alat.")
        print("  3. Uji termurah dulu yang membedakan hipotesis (refresh, jaringan lain, cek login).")
        print("  4. Deep search bukti luar: think.py deepsearch \"<topik>\"")
        print("  5. Skor opsi nilai*2-risiko, kerjakan tertinggi, verifikasi saldo/My Tasks.")
    print("\nBATAS TETAP: tanpa hack cooldown/slot, bukti palsu, deposit, akun baru tanpa persetujuan.")

def resolve(masalah):
    """Agent problem resolution: lingkaran otonom deteksi->klasifikasi->analisa->
    deep search->putuskan->bertindak->verifikasi->belajar, sampai selesai/terblokir sah."""
    print(f"AGENT PROBLEM RESOLUTION: {masalah}\n")
    langkah = [
        ("1 DETEKSI", "Catat pesan persis, jam WIB, jaringan, nama/nominal tugas, saldo sebelum."),
        ("2 KLASIFIKASI", "Batas situs / batas jaringan sosial / sesi-login / alat VM / manual-akun lain."),
        ("3 DEEP ANALYSIS", f'think.py deepanalysis "{masalah}" — hipotesis + matriks skor.'),
        ("4 DEEP SEARCH", "Bila hipotesis lemah: think.py deepsearch, eksekusi pencarian web, nilai bukti."),
        ("5 PUTUSKAN", "Pilih siasat skor tertinggi yang sah; catat: think.py catat \"<keputusan>\"."),
        ("6 BERTINDAK", "Jalankan siasat di cloud/VM sesuai venue; satu perubahan tiap percobaan."),
        ("7 VERIFIKASI", "Cek saldo/My Tasks/status tugas berubah; tanpa perubahan = belum selesai."),
        ("8 BELAJAR", "think.py belajar \"<siasat>\" berhasil|gagal — run berikut membaca riwayat."),
        ("9 ULANGI/ESKALASI", "Gagal: opsi skor berikutnya. Semua gagal sah: laporkan blocker + siasat + kapan lagi; gerbang user (login/akun/uang) diajukan satu persetujuan spesifik."),
    ]
    for nama, isi in langkah:
        print(f"{nama}: {isi}")
    hasil = cocok(masalah)
    if hasil:
        print(f"\nJALAN PINTAS BASIS PENGETAHUAN: {hasil[2]}")
    print("\nBerhenti hanya bila: selesai terverifikasi, terblokir sah sesudah semua opsi,")
    print("atau gerbang yang hanya bisa user. Jangan berhenti di percobaan pertama.")

def belajar(teks):
    bagian = teks.rsplit(" ", 1)
    hasil = bagian[-1].lower() if len(bagian) == 2 else ""
    if hasil not in ("berhasil", "gagal"):
        print('Format: think.py belajar "<siasat>" berhasil|gagal'); return
    catat(f"BELAJAR [{hasil}] {bagian[0]}")

def statistik():
    if not LOG.exists():
        print("Belum ada data."); return
    baris = [json.loads(b) for b in LOG.read_text().strip().splitlines() if b.strip()]
    berhasil = sum(1 for b in baris if "BELAJAR [berhasil]" in b["keputusan"])
    gagal = sum(1 for b in baris if "BELAJAR [gagal]" in b["keputusan"])
    print(f"Keputusan tercatat: {len(baris)} | siasat berhasil: {berhasil} | gagal: {gagal}")
    if berhasil + gagal:
        print(f"Tingkat keberhasilan siasat: {berhasil/(berhasil+gagal)*100:.0f}%")

def otak(masalah):
    """Otak berfikir penuh: analisa + deep analysis + resolve dalam satu perintah."""
    analisa(masalah); print("\n" + "=" * 60 + "\n")
    deepanalysis(masalah); print("\n" + "=" * 60 + "\n")
    resolve(masalah)

def catat(teks):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    baris = {"waktu": datetime.now(WIB).isoformat(timespec="seconds"), "keputusan": teks}
    with LOG.open("a") as f:
        f.write(json.dumps(baris, ensure_ascii=False) + "\n")
    print(f"Tercatat {baris['waktu']}: {teks}")

def riwayat(n=10):
    if not LOG.exists():
        print("Belum ada keputusan tercatat."); return
    for baris in LOG.read_text().strip().splitlines()[-n:]:
        d = json.loads(baris)
        print(f"{d['waktu']}  {d['keputusan']}")

# --- Sambungan otak ke ai-free-router (gratis, tanpa biaya tambahan) ---
def tanya(prompt):
    """Tanya model gratis lewat ai-free-router; hanya teks tidak sensitif."""
    import subprocess
    r = subprocess.run(
        ["python3", str(Path.home()/"workspace/tools/ai-free-router/router.py"), "ask", prompt],
        capture_output=True, text=True, timeout=180)
    print(r.stdout.strip() or r.stderr.strip())

if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__); sys.exit(0)
    perintah, sisa = args[0], " ".join(args[1:])
    if perintah == "analisa" and sisa: analisa(sisa)
    elif perintah == "deepsearch" and sisa: deepsearch(sisa)
    elif perintah in ("deepanalysis", "deep-analysis") and sisa: deepanalysis(sisa)
    elif perintah in ("resolve", "problem-resolution") and sisa: resolve(sisa)
    elif perintah == "otak" and sisa: otak(sisa)
    elif perintah == "belajar" and sisa: belajar(sisa)
    elif perintah == "statistik": statistik()
    elif perintah == "tanya" and sisa: tanya(sisa)
    elif perintah == "catat" and sisa: catat(sisa)
    elif perintah == "riwayat": riwayat()
    else:
        print(__doc__); sys.exit(1)

