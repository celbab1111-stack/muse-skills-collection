# Penjaga Sesi Login pr.social

Alat kuat dan tahan lama untuk memantau sesi login dan memulihkannya
bila hilang. pr.social adalah pekerjaan prioritas utama; alat ini
menjaga 5 akunnya: pr.social celbab1111, TikTok @rin85o,
Instagram @rettyi546, X @celbab1111, Telegram @SIGMA393.

## Cara pakai

```bash
python3 ~/workspace/tools/prsocial-session-guard/guard.py          # status semua sesi
python3 ~/workspace/tools/prsocial-session-guard/guard.py pulih tiktok
python3 ~/workspace/tools/prsocial-session-guard/guard.py catat tiktok login "verifikasi selesai"
python3 ~/workspace/tools/prsocial-session-guard/guard.py uji      # uji pemulihan kering
python3 ~/workspace/tools/prsocial-session-guard/guard.py log 10
# atau lewat toolkit:
python3 ~/workspace/tools/prsocial-toolkit/toolkit.py sesi
```

## Tahan lama

- State persisten `state/sessions.json`, ditulis atomik (tmp + replace)
  sehingga tidak rusak bila proses mati di tengah.
- Log kejadian bergilir `state/events.jsonl`, 500 baris terakhir.
- Tidak bergantung satu proses: tiap perintah membaca state dari disk,
  jadi restart VM tidak menghilangkan catatan sesi.

## Buku pemulihan (bila sesi hilang)

1. Cek dulu sesi benar hilang atau halaman macet; muat ulang sekali.
2. Login Google tersimpan dulu, lalu X bila Google tidak bisa.
3. Password/OTP hanya Secure Vault/kartu aman; tidak ditebak, tidak di chat.
4. CAPTCHA/verifikasi email: user ambil alih browser cloud sekali,
   sesudahnya sesi tersimpan.
5. Verifikasi profil tampil login, catat dengan `guard.py catat`.
6. Tetap gagal: berhenti dan laporkan; jangan login paksa berulang.

## Keamanan dan batas jujur

- Alat ini TIDAK menyimpan cookie, password, token, atau OTP.
- Alat tidak bisa memulihkan akun yang kredensialnya hilang total
  tanpa user: verifikasi email/CAPTCHA dan kartu aman tetap butuh tangan user.
- Jadwal run pr.social tiap 2 jam tidak diubah alat ini.
