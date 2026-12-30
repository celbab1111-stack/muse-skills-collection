# ai-free-router

Router AI gratis untuk VM ini, dibuat 11 Des 2026 atas perintah user
"Buatkan router AI gratisnya sekarang", berdasarkan katalog
[aifree.dev/tools](https://aifree.dev/tools) (Free LLM API picker,
Rate-limit calculator, Free GPU quotas; dicek 11 Des 2026).

## Masalah yang diselesaikan

Tugas AI berhenti saat satu provider kena rate limit / sibuk (429/503).
Router mencoba provider aktif berurutan, memberi cooldown 5 menit ke
provider yang kena limit, lalu lanjut ke provider berikutnya — tanpa
menunggu user.

## Yang sudah aktif vs pending

- **Aktif sekarang:** Gemini, lewat wrapper Secure Vault `custom.gemini`.
  Router tidak pernah melihat, menyimpan, atau mencetak API key.
- **Pending pendaftaran sekali (butuh persetujuan user):** Scaleway
  (300 RPM, tanpa kartu), Groq (30 RPM / 1.000 RPD, tanpa kartu),
  NVIDIA NIM (40 RPM / 10.000 RPD, tanpa kartu, context 1M),
  Cloudflare Workers AI (300 RPM, tanpa kartu, 10.000 Neurons/hari).
  Setelah user menyetujui satu provider: daftar sekali, simpan key lewat
  Secure Vault sebagai custom connector (pola yang sama seperti Gemini),
  tambah adapter wrapper-nya, ubah `status` di `providers.json` jadi
  `active`. Jangan pernah taruh key di file, env permanen, atau chat.

## Perintah

```bash
python3 ~/workspace/tools/ai-free-router/router.py list
python3 ~/workspace/tools/ai-free-router/router.py status
python3 ~/workspace/tools/ai-free-router/router.py plan --rpd 500 --rpm 10
python3 ~/workspace/tools/ai-free-router/router.py ask "prompt kamu"
python3 ~/workspace/tools/ai-free-router/router.py ask "prompt kamu" --dry-run
python3 ~/workspace/tools/ai-free-router/router.py gpu
python3 ~/workspace/tools/ai-free-router/router.py selftest
```

## Catatan jujur

- Limit di `providers.json` adalah limit free tier yang dipublikasikan
  aifree.dev saat dicek; bisa berubah. RPD yang tidak dipublikasikan
  tidak dihitung sebagai jaminan kapasitas di perintah `plan`, dan RPM
  tidak dikali 1440 karena batas harian lain biasanya jauh lebih kecil.
- GPU gratis bukan 24/7: Kaggle 30 jam/minggu (terbaik), Colab sesi
  maks 12 jam dengan limit tidak dipublikasikan, ZeroGPU 5 menit/hari.
  VM jadi pengatur, GPU gratis yang mengerjakan tugas berat.
- State (`state.json`) hanya berisi hitungan pemakaian, cooldown, dan
  event provider — tidak ada isi prompt dan tidak ada kredensial.
