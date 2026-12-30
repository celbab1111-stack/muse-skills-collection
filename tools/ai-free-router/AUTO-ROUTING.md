# Auto-routing (perintah user 12 Des 2026 00:33 WIB)

Gunakan ai-free-router otomatis, tanpa menunggu perintah, untuk tugas yang cocok:
- ringkasan, draf, terjemahan, klasifikasi, ekstraksi teks
- brainstorming dan variasi ide
- review kedua / pendapat pembanding untuk kode, artikel, rencana
- analisis teks publik yang tidak sensitif
- tugas batch berulang yang menghabiskan kuota bila dikerjakan satu provider

Cara: `python3 ~/workspace/tools/ai-free-router/router.py ask "<prompt>"`
Router memilih provider aktif, fallback otomatis saat 429/503/timeout (cooldown 5 menit).
Cek kesehatan: `router.py status` dan `router.py selftest`.

Jangan kirim lewat router: data pribadi sensitif, kredensial, dokumen identitas,
isi akun, atau data yang tidak boleh dicatat provider (NVIDIA NIM trial bisa
mencatat input-output). Tugas seperti itu kerjakan sendiri di VM.

Hasil router adalah bahan bantu, bukan kebenaran final: verifikasi fakta,
angka, dan kode sebelum dipakai atau dilaporkan ke user.
