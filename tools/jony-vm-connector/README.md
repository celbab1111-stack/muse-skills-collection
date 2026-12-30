# Sambungan Jony APK Mod (HP) <-> VM

Alat lengkap (apktool 3.0.3, jadx 1.5.7, smali/baksmali, androguard,
bundletool, uber-apk-signer, aapt2) tetap di VM. HP hanya mengirim
perintah dan menerima hasil.

## Kenapa arahnya dibalik

VM Muse tidak bisa menerima koneksi masuk dari tailnet: interface VM
hanya `lo` dan `host0`, dan tunnel Tailscale runtime hanya untuk koneksi
keluar (terverifikasi 20 Des 2026). Jadi:

1. Aplikasi Jony APK Mod v15 di HP membuka server antrean port **8766**
   (terjangkau lewat Tailscale HP).
2. `phone_poller.py` di VM mengambil perintah **keluar** lewat tunnel
   proxy CONNECT :3130 — arah VM->HP yang sudah terbukti pada
   Jony Game Controller.
3. VM menjalankan perintah daftar-putih, hasil teks/APK dikirim balik
   ke HP dan tersimpan di folder aplikasi `JonyApkMod/hasil-vm-*.apk`.

`server.py` (127.0.0.1:8767) adalah mesin perintah yang sama untuk tes
lokal di VM; tidak membuka port publik.

## Perintah daftar putih (tidak ada shell bebas)

`ping`, `status`, `inspect`, `decode-list`, `jadx-ringkas`,
`rebuild-sign`, unggah APK (maks 300 MB), unduh hasil.
Perintah lain ditolak 403. Semua permintaan wajib token
(header `X-Jony-Token`); token salah ditolak 401.

## Cara pakai (user)

1. Pasang `Jony-APK-Mod-v15.apk` menimpa versi lama (tanda tangan sama).
2. Pastikan Tailscale di HP menyala.
3. Buka menu **Sambung VM**, salin token dari file token yang diberikan
   Jony, tekan **SIMPAN TOKEN + NYALAKAN SERVER ANTREAN**.
4. Tekan **TES KONEKSI**, lalu **PILIH APK**, lalu tombol perintah
   (INSPECT / DECODE-LIST / JADX-RINGKAS / REBUILD-SIGN).
5. VM mengambil antrean tiap ±10 detik. Hasil muncul di log menu yang
   sama; APK hasil rebuild tersimpan sebagai `hasil-vm-*.apk`.

## Ganti token

Hapus `token.txt` di folder ini, jalankan `bash start.sh` (token baru
dibuat acak, mode 600), lalu salin token baru ke aplikasi. Token lama
langsung tidak berlaku. Token tidak pernah ditulis ke chat/log.

## Nyalakan / periksa di VM

```bash
bash ~/workspace/tools/jony-vm-connector/start.sh
```

Aman dijalankan berulang (watchdog sederhana; systemd user tidak ada di
VM ini). Log di `logs/` tanpa token. Alamat HP bawaan pengambil antrean
`100.108.173.4:8766`; bila IP Tailscale HP berubah, tulis `IP:8766`
baru ke `phone.txt` di folder ini.

## Batas jujur

- Arah HP->VM langsung memang tidak bisa; jalur antrean di atas belum
  teruji ke HP asli sampai user memasang v15, menyalakan server antrean,
  dan VM berhasil mengambil perintah pertama.
- Hanya APK milik sendiri / berizin / open-source. Tidak untuk bypass
  lisensi, cheat game online, atau aplikasi bank.
- Hasil rebuild tanda tangannya berubah dari aslinya: uninstall versi
  lama dulu sebelum memasang hasil. Aplikasi dengan Play Integrity /
  cek tanda tangan biasanya menolak jalan setelah diubah.

## Perintah bebas (v17, 22 Des 2026)

Menu Sambung VM kini punya kolom **PERINTAH BEBAS**: teks bahasa
Indonesia seperti di chat (maks 2000 huruf), APK opsional. Teks tidak
pernah dijalankan sebagai shell. Alurnya di `bebas.py`:

- **Ditolak langsung**: bypass lisensi/premium, cheat game online,
  membobol bank/dompet, shell bebas, mengambil kredensial, crack/keygen.
- **Resep otomatis** (hasil langsung balik ke HP): periksa/analisis/
  info/SDK/izin -> inspect; bongkar -> decode-list; jadx/baca kode ->
  jadx-ringkas; bangun ulang/tanda tangan -> rebuild-sign; ganti nama
  aplikasi jadi <nama> -> decode, ubah label, rebuild+sign+verify;
  status VM.
- **Menunggu agen**: perintah khusus lain (mis. hapus iklan paksa
  sisakan rewarded, edit smali khusus) disimpan di
  `inbox/hp-<id>/` (perintah.txt, input.apk, status.json
  state=menunggu-agen). Cron `jony-apkmod-inbox-agen` memeriksa tiap
  ±5 menit; agen mengerjakan dengan toolkit VM, menulis result.apk +
  laporan ke status.json (state=selesai), poller mengirim balik ke HP,
  dan hasil dilaporkan ke chat. Inbox kosong = cron diam.

Jeda yang dirasakan: resep otomatis ±10 detik (antrean) + waktu alat;
perintah khusus sampai ±5 menit menunggu cron + waktu pengerjaan.
Server antrean dan Tailscale HP harus tetap menyala agar hasil diterima.
