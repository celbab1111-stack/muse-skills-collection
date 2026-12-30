# Agen AI Visual Android (prototipe VM)

Membaca layar HP, mengenali gambar/elemen, memutuskan tindakan berikutnya:
main puzzle -> buka iklan rewards -> tunggu iklan selesai penuh -> kenali X
-> tutup X -> verifikasi kembali ke game. Bisa diberi perintah bahasa
Indonesia dan mengingat caranya per game.

## Isi
- `agent.py` — detektor X (template matching numpy, OpenCV bila ada),
  klasifikasi layar, mesin keadaan PUZZLE/BUKA_IKLAN/TUNGGU_IKLAN/
  TUTUP_X/VERIFIKASI, sumber layar dummy/ADB/konektor Jony, LLM vision
  opsional via ai-free-router (env `AI_ROUTER_URL`, kunci di Secure Vault).
- `perintah.py` — instruksi bebas Indonesia -> rencana + konfirmasi sekali
  -> jalan sambil lapor tiap langkah. Perintah cepat: mulai, jeda, lanjut,
  berhenti, ulangi, status, ingat cara ini, lupakan game ini,
  apa yang diingat.
- `memori.py` — memori prosedural per game (`memory/<game>.json`):
  langkah berhasil, posisi X per jaringan iklan, template tombol,
  kegagalan dihindari. Putar ulang dari memori dulu tanpa LLM; LLM hanya
  bila layar berubah/tidak dikenal; hasil memperbarui memori.
- `test_dummy.py` — uji kering gambar dummy, 6/6 lolos.

## Gerbang keamanan (tidak bisa ditimpa instruksi)
Iklan ditonton penuh min 12 dtk; hanya X pojok skor >=0,55 ditutup;
tidak pernah klik CTA/Download/Install/Beli; ragu -> berhenti dan lapor;
reward tidak dipalsukan, verifikasi layar kembali ke game.

## Uji
`python3 test_dummy.py` — deteksi X skor 0,780 di (494,46), endcard CTA
terdeteksi, parser rencana benar, jalan penuh 1 ketukan X saja, memori
simpan -> putar ulang tanpa LLM -> perbarui (putaran sukses 1->2) -> lupakan.

## Langkah user untuk uji live di HP asli
1. Pasang/timpa Jony Game Controller terbaru di OPPO (jangan hapus data),
   nyalakan Aksesibilitas + overlay, buka kunci layar.
2. Tailscale HP menyala; token konektor dari aplikasi diberikan ke Jony
   lewat chat foto seperti sebelumnya (tidak disimpan).
3. Sebutkan satu game puzzle + tombol iklan rewards-nya; uji 1 putaran
   diawasi, verifikasi reward berubah di saldo game sebelum ulangan banyak.

Belum teruji di HP asli — prototipe VM saja.
