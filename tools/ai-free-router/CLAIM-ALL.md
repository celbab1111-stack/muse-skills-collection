# Claim semua tool gratis aifree.dev — status 11 Des 2026 16:37 WIB

Sumber live: https://aifree.dev/tools dan /tools/free-tier-index
- 410 offers tracked, 364 never ask for a credit card (halaman live 11 Des 2026).
- Halaman /tools sendiri adalah utilitas katalog (LLM picker, rate-limit
  calculator, stack builder, GPU quotas, free-tier index, scam list),
  bukan tombol claim. Claim terjadi di situs provider masing-masing.

## Sudah terpasang & aktif di VM (2)
- Gemini API — Secure Vault custom.gemini, tes live OK.
- AgentRouter — saldo kredit gratis $175, Secure Vault custom.agentrouter,
  model gpt-6.2-astra/sol, tes live OK.
- Router fallback 429/503 -> cooldown 5 menit -> provider berikut: selftest OK.
- Vercel + GitHub + Google Drive sudah terhubung sebagai connector (di luar router).

## Terpasang di router, menunggu claim key (18)
Prioritas claim (recurring, tanpa kartu, API bisa dipasang di VM):
Groq (signup_blocked di perangkat), Cloudflare Workers AI (Unable to sign in
setelah Google), NVIDIA NIM, Scaleway (kuota 1jt token sekali, terakhir),
OpenRouter 50/hari, Cohere 1.000/bln, Infron 1.000/hari, Requesty 200/hari,
Routeway 200/hari, OrcaRouter 50/hari, AnyAPI 100rb token/hari,
APInex 25jt token/hari, FreeModel 1jt token/bln, Gonka 1jt token/bln,
CleanAPIs 500rb token/bln, Agnes AI, BAI Limited, BigModel GLM Flash.
Mistral TIDAK dikerjakan: user membatalkan 11 Des ("Batal kan saja").

Adapter generik OpenAI-compatible sudah siap di router.py. Provider baru
diaktifkan hanya setelah: key masuk Secure Vault (tidak pernah di chat/file),
base_url + model terverifikasi dari dokumentasi provider, tes 1 panggilan OK.

## Tidak di-claim massal, alasannya
Sisa katalog ±390 offer sebagian besar: aplikasi web sekali pakai
(image/video/suara/slide/resume/detektor), duplikat fungsi yang sudah ada,
program student/startup yang butuh verifikasi status, offer berkartu,
atau trial sekali habis. Membuat ratusan akun sekaligus berisiko ban,
verifikasi HP/email beruntun, dan tidak menambah kemampuan VM.
Yang berguna untuk VM (API LLM, hosting, GPU, vector, OCR, scraping)
masuk antrean claim di atas / connector yang sudah ada; GPU gratis:
Kaggle 30 jam/minggu, Colab, ZeroGPU 5 mnt/hari (router.py gpu).

## Aturan claim
- Gratis saja: tanpa kartu, tanpa bayar, tanpa upgrade.
- Pakai akun Google/GitHub yang sudah login saja; jangan masukkan
  password/kode yang tidak tersedia; berhenti di verifikasi HP.
- API key bernama `ai-free-router`, nilai key tidak pernah ditampilkan
  di chat/laporan; masuk Secure Vault saja.
- Satu provider selesai + terverifikasi, baru lanjut berikutnya.

Update 11 Des 17:11 WIB: user "Gunakan akun tersimpan". Terverifikasi:
tidak ada login OpenRouter tersimpan, ada login GitHub tersimpan.
Tugas OpenRouter tetap menunggu kartu masuk aman meski sudah diperintah
Continue with GitHub memakai akun tersimpan. Supaya tidak macet, batch 2
dimulai terpisah di browser perangkat: NVIDIA NIM -> Scaleway -> Cohere,
dengan instruksi akun tersimpan/GitHub-Google OAuth sejak awal.
Update 11 Des 17:51 WIB: batch Infron -> Requesty -> Routeway berakhir
tanpa hasil akhir yang bisa dikonfirmasi. Tidak dapat dipastikan apakah
free tier ter-claim atau API key dibuat untuk ketiganya; tidak ada bukti
pembayaran/tindakan sensitif selesai. Ketiganya tetap pending_signup,
jangan dicatat ter-claim/aktif. Akun GitHub lain terdeteksi apacce1996;
Scaleway menerima OAuth-nya sampai formulir konfirmasi email + nama
(Muhamad Shobirin), belum ada kartu/HP diminta saat itu.
Update 11 Des 17:51 WIB: user "Kerjakan satu persatu". Tugas OpenRouter
paralel ditutup/dihentikan (tindakan eksternal yang mungkin sudah terjadi
tidak terverifikasi/dibatalkan). Satu-satunya claim berjalan: Scaleway.
Antrean satu-per-satu setelah Scaleway selesai + key terpasang/tertes
atau terblokir pasti: OpenRouter, Cohere, Infron, Requesty, Routeway,
OrcaRouter, AnyAPI, APInex, FreeModel, Gonka, CleanAPIs, Agnes, BAI,
BigModel, NVIDIA, Groq, Cloudflare. Jangan paralel.
Update 11 Des 17:52 WIB: user "Kerjakan yang tidak memerlukan otp no hp".
Filter antrean: hanya provider tanpa OTP/verifikasi nomor HP. NVIDIA
(mungkin verifikasi HP) dan Groq (pernah minta verifikasi ponsel/signup
blocked) dikeluarkan dari antrean. Antrean satu-per-satu: Scaleway
(berjalan; berhenti seketika bila minta OTP HP/kartu), OpenRouter, Cohere,
Infron, Requesty, Routeway, OrcaRouter, AnyAPI, APInex, FreeModel, Gonka,
CleanAPIs, Agnes, BAI, BigModel, Cloudflare. Provider yang di tengah jalan
meminta OTP HP langsung dilewati dan dicatat terblokir OTP, lanjut berikutnya.
Update 11 Des 18:00 WIB: Scaleway SELESAI sampai akun+key, BELUM bisa dipakai.
Akun dibuat GitHub apacce1996, organisasi Personal/Indonesia/Muhamad Shobirin,
alamat billing Semarang dilengkapi, Payment method dilewati "Add later",
tanpa OTP HP/kartu/pembayaran. API key ai-free-router dibuat gratis, dialog
key sekali-tampil ditinggal terbuka di console.scaleway.com/iam/api-keys.
Penghambat pemakaian: rate limit Generative APIs 0 tokens/minute,
"Verify your identity to increase your limits" + banner register payment
method. Free tier 1.000.000 token belum terbukti aktif. Status tetap
pending (bukan active) sampai key masuk Secure Vault + tes panggilan lolos.
Berikutnya satu-per-satu tanpa OTP HP: OpenRouter.
Update 11 Des 18:14 WIB: user "Langsung ambil alih dan jalankan semua".
Tugas perangkat dilanjutkan: (1) salin key Scaleway dari dialog terbuka
ke formulir konektor aman custom.scaleway tanpa lewat chat; bila terblokir
laporkan + jaga tab key. (2) Lanjut satu-per-satu tanpa OTP HP/kartu:
OpenRouter, Cohere, Infron, Requesty, Routeway, OrcaRouter, AnyAPI,
APInex, FreeModel, Gonka, CleanAPIs, Agnes, BAI, BigModel, Cloudflare.
GitHub apacce1996, nama Muhamad Shobirin, Indonesia. Provider minta
OTP HP/kartu/password tak tersedia langsung dilewati + dicatat.
Update 11 Des 19:15 WIB: user "Jeda dulu". Tugas claim di browser perangkat
diperintahkan berhenti segera, semua tab key dijaga terbuka, laporan
interim per provider diminta. Jangan lanjutkan claim sampai user bilang lanjut.
Hasil interim 11 Des 19:15 WIB (dijeda user, semua tab key terbuka):
KEY DIBUAT + free tier ter-claim: OpenRouter (model $0), Cohere (free trial
rate-limited), Requesty (4 model gratis), Routeway (200 req/hari + Gemma
400rb token/hari), CleanAPIs (0,5M token/bln), Agnes (gratis waktu terbatas).
KEY DIBUAT, gratis TIDAK terverifikasi: OrcaRouter (saldo $0), BAI (kredit 0,
model berbayar/top-up), Scaleway (limit 0, verifikasi identitas/pembayaran;
transfer key ke konektor aman terblokir ERR_BLOCKED_BY_CLIENT, dialog terbuka).
TERBLOKIR tanpa key: Infron (saldo min $5), APInex (top-up $7 dulu),
AnyAPI/FreeModel/Gonka (tanpa GitHub, hanya Google/email+password),
BigModel (login HP +86 SMS). Cloudflare: belum selesai saat jeda, token
belum terkonfirmasi. Router tetap 2 aktif (Gemini+AgentRouter); key-key baru
belum masuk Secure Vault, belum dites, belum aktif di router.
