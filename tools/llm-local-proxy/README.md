# llm-local-proxy — sambungan LLM untuk browser-use / Stagehand / Skyvern

Dibuat 29 Des 2026 atas perintah user "Sambungkan pasangkan Dan pakai".

- `proxy.py` — server lokal OpenAI-compatible di http://127.0.0.1:18787/v1
  Meneruskan chat/completions ke openrouter.ai memakai surrogate Secure Vault
  (custom.openrouter). Kunci asli tidak pernah ada di file, env, atau chat.
  Model default: openrouter/free (fallback otomatis antar model gratis).
- `run_browser_use.sh` — menyalakan proxy + Chromium lokal (proxy relay VM
  127.0.0.1:8888, CDP 9223) lalu menjalankan test_browser_use.py.
- `test_browser_use.py` — agen browser-use 1.0.12, ChatOpenAI base_url lokal,
  Browser(cdp_url=...). Catatan: Browser("chromium") bawaan gagal egress
  (ERR_TUNNEL_CONNECTION_FAILED) karena flags tetap tanpa proxy; jalur CDP
  Chromium sendiri yang terbukti memuat halaman.

Terbukti 29 Des 2026: proxy menjawab completion dari model gratis upstream;
agen browser-use menjalankan langkah tool-call dan halaman https://example.com
termuat nyata (title "Example Domain") lewat relay. Penilaian akhir agen
lambat karena model gratis reasoning; jangan jadikan jalur tugas kritis waktu.

Stagehand/Skyvern diarahkan ke endpoint yang sama:
OPENAI_BASE_URL=http://127.0.0.1:18787/v1, api key dummy "local",
model openrouter/free. Skyvern tetap on-demand saja (RAM VM sempit).
Firecrawl tidak bisa memakai proxy ini; butuh API key Firecrawl sendiri
(klaim Google + simpan Secure Vault).
