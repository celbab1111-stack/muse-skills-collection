# Audit Skill & Software — 28 Des 2026

Audit read-only atas perintah user 06:16 WIB. Tidak ada yang diinstall/diupgrade/diubah.

## Mesin
Ubuntu 24.04.5 LTS, kernel 7.0, 4 vCPU AMD EPYC, RAM 7,8 GiB (available ±748 MiB saat audit — sempit), disk bebas 55 GB, tanpa GPU.

## Skill: 8.369 total
- Custom 8.310 + sistem 59. Angka 8.310 terverifikasi sama dengan catatan 25 Des.
- Kualitas: 330 tipis <1 KB, 133 dalam grup duplikat persis, 338 template workflow-flow generik. Kemampuan riil jauh di bawah angka headline.
- Kuat: konten/video/3D (332), media sosial (140, kecuali TikTok tipis), dokumen (171), riset (172), browser automation (66, 0 tipis).
- Celah persis pekerjaan harian: penjaga sesi login, watchdog anti-macet sesi, kripto-airdrop/farming — tidak ada skill khusus; karena itu alatnya dibuat sendiri.

### Pilihan terbaik per bidang
| Bidang | Pilihan |
|---|---|
| Browser automation | scrapling-official, browser-automation, playwright-interactive |
| Telegram/messaging | telegram, messaging (sistem), telegram-mini-app |
| Media sosial | instagram, social-publishing (sistem), social, facebook_cli, threads; TikTok terlemah |
| Penjaga sesi/keamanan | mcp-oauth-triage, secrets-vault-manager, security-best-practices (+ alat buatan sendiri) |
| Anti-macet/monitoring | monitoring-expert, observability-designer, cron-monitoring (+ watchdog buatan sendiri) |
| Konten/video/3D | bang-motion, cartoon-3d-short, blender-image-to-3d |
| Kripto/airdrop | solana, blockchain-developer (dev, bukan farming) |
| Riset | web-search, wide-research (sistem), fact-check-x-unified |
| Dokumen | documents (sistem), docx-official, pptx, xlsx |
| Coding/agent | agent-orchestrator, multi-agent-orchestration, claude-api, skill-creator |

## Software terpasang (versi nyata)
Modern: Node 24.22.1, Bun 1.4.4, Chrome 158-160, Playwright 1.65-1.66, Patchright 1.64.4, nodriver 0.50.99, scrapling 0.5.3, ffmpeg 9.1, Blender 5.3.1, yt-dlp 2026.12.12, Go 1.27.5, Rust 1.100.1, Java 21 LTS, uv 0.13.15.
Tertinggal (stok Ubuntu): Python 3.12.3, pip 24, git 2.43, curl 8.5, sqlite 3.45.1.
Tidak ada: Docker/Podman, ImageMagick, tesseract OCR, library Telegram MTProto lokal (telethon/pyrogram/aiogram).
Masalah terbesar bukan versi: PATH tidak mencakup ~/.local/bin, ~/.cargo/bin, ~/.npm-global/bin, tools/*/bin — banyak tool modern terlihat tidak ada bila dipanggil polos; Playwright di ~/.local rusak via python polos, yang utuh hanya scrapling-venv.

## Alat buatan sendiri
tools/ 92 entri ±24,4 GB (mayoritas aplikasi pihak ketiga + venv).
Sehat/terawat: keluarga penjaga sesi (telegram_guard, akun2_guard, cloud-session-guard ber-test, social-session-guard ber-test), relay vm_browser_proxy.py, suncrown, jony-task-runner v4.
Usang/duplikat: otherside 1.259 file versi menumpuk, dua pintu APK, userscript v1-v3, paket kripto November, file .bak jangan dijalankan.

## Stack final mulai sekarang
1. Penjaga sesi + sosmed + Telegram: Python di venv eksplisit (scrapling-venv pola), Patchright/Playwright 1.65+, Chrome for Testing, relay 127.0.0.1:8888, snapshot sha256 lokal. Path penuh selalu, jangan andalkan PATH.
2. Browser automation/riset: skill scrapling-official + browser-automation; cloud browser untuk tugas web umum.
3. Konten: bang-motion + cartoon-3d-short + Blender 5.3.1 + ffmpeg 9.1 + yt-dlp + edge-tts; render CPU, jadwalkan saat sesi browser ringan.
4. Dokumen: documents sistem + docx-official/pptx/xlsx.
5. Agent/coding: agent-orchestrator + multi-agent-orchestration; Node 24/Bun untuk JS.
6. Kripto/airdrop: tidak ada skill farming; pakai alat buatan sendiri + verifikasi manual, jangan percaya katalog.

## Rekomendasi upgrade (belum dilakukan, butuh persetujuan)
1. Perbaiki PATH untuk skrip sendiri / standarkan venv eksplisit — risiko rendah, manfaat langsung anti-gagal panggil.
2. Bersihkan cache Playwright 3 versi Chromium (1,8 GB) sisakan terbaru — risiko rendah.
3. Python 3.13+ via uv untuk venv baru (bukan ganti sistem) — risiko sedang, uji per alat.
4. Pasang tesseract OCR bila perlu baca teks gambar lokal — risiko rendah.
5. Arsipkan versi lama otherside + tetapkan satu pintu APK — butuh persetujuan, jangan hapus membabi buta.
6. RAM adalah bottleneck: batasi sesi Chromium paralel + render bersamaan; upgrade RAM hanya bila platform mengizinkan.
Tidak dipakai lagi: template workflow-flow, duplikat -official ganda (pilih satu), paket kripto November, userscript v1-v3, contoh vm-browser-playwright lama.
