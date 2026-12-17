---
name: phone-egress
description: Egress IP rumah lewat HP Android user via Tailscale, tanpa Termux (Every Proxy) atau tinyproxy. Relay VM 127.0.0.1:8890 untuk X/pr.social yang menolak IP datacenter.
---

# Phone Egress

Alat: `~/workspace/tools/datacenter-ip-escape/phone_egress_toolkit.py`
HP user: 100.74.181.42 (tailnet). Muse terhubung ke tailnet yang sama.
Tailscale bawaan Muse tidak mendukung exit-node; HP menjalankan proxy
(Every Proxy HTTP 8080 tanpa Termux, atau tinyproxy 8889 via Termux).

## Perintah
- `python3 ~/workspace/tools/datacenter-ip-escape/phone_egress_toolkit.py scan`
- `... serve`  relay 127.0.0.1:8890, auto-pilih port HP yang hidup
- `... test`   IP keluar + x.com lewat relay
- `... watch`  pantau proxy HP hidup/mati

## Aturan
- Alat lain memakai `EGRESS_PROXY=http://127.0.0.1:8890` + cek fail-closed
  (`egress_check.py`) sebelum jalan; jangan fallback diam-diam ke IP datacenter.
- Password proxy HP hanya dari env `PHONE_PROXY_PASSWORD`/Secure Vault,
  tidak pernah di chat/file/laporan.
- Satu profil satu sesi; login X/pr.social sekali lalu sesi persisten.
- Hormati aturan situs, rate-limit manusia, tanpa solver CAPTCHA/Turnstile.
- HP harus online, Tailscale + aplikasi proxy berjalan.
