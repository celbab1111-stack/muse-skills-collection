# Agen Browser Main Game

Agen AI yang diberi instruksi umum ("Mainkan game ini.") lalu membaca
screenshot, memutuskan tindakan, dan bermain sendiri.

## Komponen
- `loop_agent.py` — loop utama Playwright: screenshot bergrid →
  model vision memutuskan satu tindakan JSON → klik/tombol →
  grounding klik dua tahap (crop zoom) → ulangi. Memori cara per
  domain di `memory/`, `--replay` memutar ulang tanpa LLM.
- `config.json` — SATU tempat ganti model/backend:
  `{"backend": "gemini-vision", "model": "gemini-3.1-flash-lite", "fallback_models": [...]}`.
  Backend lain: `router` (ai-free-router, teks saja).
- `bridge.py` — jembatan OpenAI-compatible lokal 127.0.0.1:18766 ke
  ai-free-router + vision Gemini, untuk browser-use. Terbangun dan
  menjawab, tapi browser-use 1.0 mentok timeout streaming karena
  router lambat (107 dtk/panggilan); loop sendiri yang terbukti.
- `main_game.py` — runner browser-use lewat jembatan.

Kunci LLM tidak pernah menyentuh file: wrapper Secure Vault
`custom.gemini` (perintah baru `generate-image`) dan router yang
memanggilnya.

## Bukti uji 28 Des 2026
play2048.co, instruksi hanya "Mainkan game ini.", 8 langkah,
439,7 dtk: model mengenali 2048, mencoba tutup popup, memulai game,
lalu ArrowUp/Left/Down/Right dengan alasan strategi; papan akhir
berisi ubin 2, 4, 2, 4 (penggabungan terjadi). Replay memori:
8 tindakan sama dalam 20,7 dtk tanpa LLM.

## Batas jujur
- Grounding koordinat model lite meleset ±85px pada target kecil;
  crop zoom tahap 2 membantu tapi belum presisi selalu.
- Model gratis sering 503 high demand; fallback berurutan dipakai.
- Relay VM kadang timeout membuka situs.
- Model lebih pintar (GPT/Claude/Grok resmi) bisa dipasang lewat
  config yang sama bila user menyediakan kunci API resmi/berbayar
  lewat Secure Vault; Claude Code adalah agen coding, bukan model
  vision browser.
