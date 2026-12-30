# vm-escape — alat yang tidak bisa dari VM menjadi bisa

Tujuan (perintah user 11 Des 13:04 WIB): **pengerjaan otomatis tetap jalan tanpa user harus login ulang dan mengerjakan manual sendiri.**

## Prinsipnya

Blokir di VM itu hampir selalu salah satu dari tiga hal, bukan "skill kurang canggih":
1. **IP datacenter ditolak** (X 403, Turnstile pr.social) — solusinya IP lain, bukan browser lebih stealth.
2. **Sesi login tidak ada di cloud** (Telegram Web QR) — solusinya pakai browser yang sesinya sudah ada, bukan login ulang tiap run.
3. **Sesi mati karena diganggu** (sesi ganda, logout, tab ditutup) — solusinya satu sesi, satu profil, jangan diganggu.

Jadi alat ini tidak "memecahkan" CAPTCHA atau menebak password. Alat ini **mengarahkan tiap tugas ke jalur yang sesinya sudah hidup**, supaya cron otomatis bisa jalan terus tanpa login ulang.

## Supaya otomatis jalan tanpa login ulang

1. **Satu profil, satu sesi.** CapsGame dan Age of Shards jalan di cloud 1, profil default, cookie tersimpan di sana. Jangan buka sesi kedua bersamaan — itu yang dulu bikin "Playing somewhere else" dan saldo salah hitung.
2. **Jangan logout / jangan tutup tab sesi live.** Run per jam hanya menutup tab game di akhir run, bukan logout.
3. **Bila sesi mati, login SEKALI saja** — lewat browser perangkat (sesi + IP rumah terpercaya) atau lewat login agent dengan login tersimpan di Secure Vault. Setelah itu biarkan cookie tersimpan di profil cloud 1, jangan diulang tiap run.
4. **Telegram Web tidak bisa diandalkan di cloud** — sesinya hanya di browser perangkat dan hilang tiap pagi. Untuk bot Telegram, jalurnya: browser perangkat sekali, atau tangkap session cookie sekali lalu kerjakan lewat HTTP dari VM.
5. **Baca situs yang blokir IP: QuanticData** (IP residensial, read-only, via MCP Claude Code). Terbukti untuk X. Jangan dipakai untuk login/posting.

## Pakai

```bash
# Diagnosa satu URL dari VM
python3 ~/workspace/tools/vm-escape/vm_escape.py check https://x.com/reapwin

# Jalur yang benar untuk satu tugas
python3 ~/workspace/tools/vm-escape/vm_escape.py route https://pr.social/login --task login
python3 ~/workspace/tools/vm-escape/vm_escape.py route https://web.telegram.org/ --task login
python3 ~/workspace/tools/vm-escape/vm_escape.py route https://x.com/reapwin --task read

# Daftar blokir yang sudah terverifikasi
python3 ~/workspace/tools/vm-escape/vm_escape.py known
```

## Hasil tes (11 Des 2026, 13:03 WIB)

- `check https://example.com` → 200, VM bisa baca langsung.
- `route https://x.com/reapwin --task read` → QuanticData (baca), login/posting lewat perangkat.
- `route https://pr.social/login --task login` → browser perangkat (Turnstile menolak IP datacenter; semua stealth browser gagal 8 Des).
- `route https://web.telegram.org/ --task login` → browser perangkat (cloud tampil QR 9–11 Des).
- Catatan tes: fetch mentah bisa 200 padahal browser di VM diblokir — jadi `check` sekarang memberi peringatan bila domain itu ada di registry blokir, dan `vm_ok` jadi false.

## Yang tetap butuh user (jujur, tidak bisa diotomatisasi)

- Scan QR Telegram sekali, isi password Google / kode OTP sekali.
- Selesaikan Turnstile sekali di perangkat (IP rumah).
- Install aplikasi di HP, bayar, connect wallet.

Itu semua **sekali saja**, bukan tiap run. Setelah sesi tersimpan, otomatisasi jalan sendiri.

## File

- `vm_escape.py` — CLI diagnosa + router + registry blokir terverifikasi.
- `README.md` — file ini.
- Skill: `~/workspace/custom-skills/vm-escape/SKILL.md` — supaya saya otomatis pakai alat ini tiap kali ada tugas yang macet di VM.

## v3 (12 Des 2026): jalur sah yang lebih canggih, bukan solver

Perintah user: cari/bangun alat lebih canggih yang mampu menembus blokir
Turnstile pr.social. Jawaban jujurnya tetap: yang menembus adalah **IP
rumahan + sesi yang sah**, bukan browser lebih stealth dan bukan solver
CAPTCHA (tidak dibangun, selamanya). v3 membuat tiga jalur sah itu
terukur kesiapannya:

### 1. `residential_check.py` — cek IP residensial dengan bukti
```bash
python3 ~/workspace/tools/vm-escape/residential_check.py          # cek penuh
python3 ~/workspace/tools/vm-escape/residential_check.py --cache  # cache <10 mnt
```
- IP keluar VM + klasifikasi datacenter/residensial (ipify + ip-api).
- QuanticData: MCP terdaftar? terjangkau? `list_proxies` total berapa?
  Kredensial config dipakai ke endpoint-nya sendiri, tidak pernah dicetak.
- Hasil 12 Des 2026: egress VM **datacenter** (Fastly AS394192, IP
  berotasi antar cek), MCP QuanticData terjangkau, **`list_proxies`
  total 0** — scrape baca tetap jalan, tapi login lewat IP rumahan
  belum bisa sampai user aktivasi paket/trial QuanticData.
- Catatan teknis: `tools/list` QuanticData besar dan sering terpotong
  egress proxy VM, jadi alat memanggil `list_proxies` langsung.

### 2. `session_capture.py` — tangkap sesi sekali, pakai dari VM
```bash
~/workspace/tools/scrapling-venv/bin/python ~/workspace/tools/vm-escape/session_capture.py capture prsocial
python3 ~/workspace/tools/vm-escape/session_capture.py import prsocial --from <storage-state.json>
python3 ~/workspace/tools/vm-escape/session_capture.py verify prsocial
python3 ~/workspace/tools/vm-escape/session_capture.py status
```
- `capture`: ekspor storage_state dari profil persisten (backup dulu,
  mode 600, tolak bila profil sedang dipakai sesi lain).
- `import`: impor storage_state hasil login sekali di perangkat.
- `verify`: satu request baca dengan cookie tersimpan; halaman publik
  200 saja BUKAN bukti login — harus ada cookie sesi + tidak dialihkan
  ke login.
- Nilai cookie/token tidak pernah dicetak/dilog, hanya nama + status.
- Tes 12 Des 2026 di example.com: capture OK, import dummy OK (backup
  otomatis), verify OK. pr.social: belum ada sesi tertangkap.

### 3. `vm_escape.py route` kini melaporkan kesiapan jalur
Untuk pr.social/X, output route berisi `path_readiness_v3` dengan urutan
**residensial -> perangkat -> tangkap sesi -> HTTP VM** dan status siap
tiap jalur dari cek nyata (bukan tebakan).

### Satu langkah user yang membuka jalur residensial
Aktivasi paket/trial QuanticData (list_proxies masih 0). Setelah aktif:
login pr.social/X SEKALI dari VM lewat IP residensial ke profil
persisten, `session_capture.py capture`, lalu semua run berikutnya
jalan dari VM tanpa perangkat dan tanpa Turnstile lagi.
