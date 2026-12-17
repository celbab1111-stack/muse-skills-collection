---
name: ai-free-router
description: Route AI tasks in this VM across free LLM providers so a rate limit on one does not stop the work. Catalog from aifree.dev/tools (checked 11 Dec 2026): Gemini active via Secure Vault wrapper; Scaleway, Groq, NVIDIA NIM, Cloudflare Workers AI pending one-time signup approval. Includes rate-limit planning and free GPU quota guidance (Kaggle/Colab/ZeroGPU). Use when an AI call hits 429/503/quota, when choosing a free LLM API, or when a heavy task needs free GPU.
version: "1.0.0"
---

# ai-free-router

Tool: `~/workspace/tools/ai-free-router/router.py`
Catalog: `~/workspace/tools/ai-free-router/providers.json`

```bash
python3 ~/workspace/tools/ai-free-router/router.py status
python3 ~/workspace/tools/ai-free-router/router.py plan --rpd 500 --rpm 10
python3 ~/workspace/tools/ai-free-router/router.py ask "prompt"
python3 ~/workspace/tools/ai-free-router/router.py gpu
python3 ~/workspace/tools/ai-free-router/router.py selftest
```

Rules:
- Gemini is the only active provider; it goes through the
  `custom.gemini` Secure Vault wrapper. Never handle raw keys.
- Pending providers (Scaleway, Groq, NVIDIA NIM, Cloudflare Workers AI)
  need the user's explicit approval for one-time signup, then their key
  goes through Secure Vault as a custom connector — never in a file,
  permanent env var, or chat. Only then flip `status` to `active` in
  `providers.json` and add the wrapper adapter.
- On 429/503/quota the router cools that provider down for 5 minutes
  and falls back to the next active provider automatically.
- Published limits change; re-check aifree.dev before relying on them.
  Unpublished RPD is not guaranteed capacity.
- Free GPU is not 24/7: Kaggle 30 h/week is the best scheduled option;
  Colab and ZeroGPU are for short tries. VM orchestrates, GPU executes.

## Auto-routing (12 Des 2026)
Gunakan router otomatis tanpa menunggu perintah untuk ringkasan, draf,
terjemahan, klasifikasi, ekstraksi, brainstorming, review kedua, dan analisis
teks publik tidak sensitif. Kebijakan lengkap:
`~/workspace/tools/ai-free-router/AUTO-ROUTING.md`. Jangan kirim data pribadi
sensitif/kredensial/dokumen identitas lewat router. Verifikasi hasil router
sebelum dipakai.
