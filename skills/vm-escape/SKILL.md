---
name: vm-escape
description: Make VM-blocked tasks work without the user re-logging in or doing them manually. Diagnose why a site/task fails from the VM (datacenter-IP 403, Turnstile, QR login, dead session) and route it to the proven working path: VM direct, QuanticData residential read-only, device browser, or one-time session capture then VM HTTP. Use whenever a task fails, stalls, or asks for login in the VM/cloud browser, and before retrying blindly.
version: "1.0.0"
---

# vm-escape

## Goal

Automation must keep running **without the user re-logging in or doing the work manually** (user order 11 Dec 2026 13:04 WIB).

## Rule 1: diagnose before retrying

Run the tool first, never retry the same blocked path blindly:

```bash
python3 ~/workspace/tools/vm-escape/vm_escape.py check <url>
python3 ~/workspace/tools/vm-escape/vm_escape.py route <url> --task read|login|upload|post|play
```

A raw HTTP 200 does NOT mean the browser/login works in the VM — X 403 and Turnstile appear in the browser, not in a raw fetch. The tool warns when a domain is in the verified block registry.

## Rule 2: routes, in order

1. **VM direct** — cloud browser / curl. Free, try first. Works for CapsGame, Age of Shards.
2. **QuanticData** — residential-IP read-only scrape via Claude Code MCP. Proven for X 403 (x.com/reapwin HTTP 200, 11 Dec 02:05 WIB). Read-only only; never for login/posting, never for ordinary web search (user rule 11 Dec 01:57 WIB).
3. **Device browser** — Chrome extension on the user's device. Home IP is trusted + login session is saved there. The only route for: Telegram Web QR login, Turnstile rejecting datacenter IP, X posting as @celbab1111, REAP SHARE.
4. **Session capture, then VM HTTP** — log in once on the device, capture the upload endpoint / session cookie once, then do the rest via HTTP from the VM (proven pattern for pr.social: session-cookie API, Turnstile only at login).
5. **One human step** — only when all automated routes fail: give the user exactly one step only they can do (scan QR, password/OTP, Turnstile on device). That step is once, not every run.

## Rule 3: keep automation alive without re-login

- One profile, one live session. CapsGame / Age of Shards run in cloud 1, default profile. Never open a second live session — that caused "Playing somewhere else" and wrong balances.
- Never log out, never close a live session tab mid-run.
- If a session dies, log in ONCE (device browser, or login agent with a saved Secure Vault login), let the cookie persist in cloud 1, then leave it alone.
- Telegram Web in the cloud is unreliable — its session lives only in the device browser and shows QR again most mornings. Do not schedule Telegram Web work in the cloud expecting it to persist.

## Verified blocks (do not re-test blindly)

- **x.com / twitter.com** — 403 datacenter IP. Read via QuanticData; login/post via device.
- **pr.social** — Turnstile rejects datacenter IP. Plain Playwright, playwright-stealth, nodriver 0.50.8, Scrapling solve_cloudflare all failed 8 Dec (token stayed 0 after 60–65 s). Login via device only.
- **web.telegram.org / telegram.org** — QR login, session only on device (cloud showed QR 9–11 Dec).
- **reap.win** — Google login stuck at password in cloud; SHARE only via device browser.

## Hard limits (do not pretend otherwise)

- No automatic Turnstile/CAPTCHA solving, no paid solvers (cost far exceeds task rewards, e.g. $0.004).
- No guessing passwords, OTP codes, or seed phrases.
- No credentials in code, logs, or memory.

## Session keeper (sekali login, jalan otomatis terus)

```bash
python3 ~/workspace/tools/vm-escape/session_keeper.py check   # cek saja
python3 ~/workspace/tools/vm-escape/session_keeper.py repair  # cek + perbaiki yang aman
python3 ~/workspace/tools/vm-escape/session_keeper.py route <url> --task read|login|upload|post|play
```

Registry sesi: `~/workspace/tools/vm-escape/sessions.yaml`. Status terakhir: `~/workspace/tools/vm-escape/status.json`.
Cron harian `vm-escape-session-keeper` (06:00 WIB, goal secure-vm-automation-toolkit) menjalankan `repair` tiap pagi dan hanya melapor bila ada yang gagal atau butuh login sekali.
Auto-repair yang aman: binary CLI hilang -> reinstall-ai-clis.sh; n8n mati -> nyalakan lagi; proxy mati -> nyalakan lagi. Tidak pernah menebak password/OTP/QR.

## Persistent profiles v2 (tanpa perangkat tiap hari)

```bash
python3 ~/workspace/tools/vm-escape/persistent_profile.py init
python3 ~/workspace/tools/vm-escape/persistent_profile.py status
python3 ~/workspace/tools/vm-escape/persistent_profile.py check telegram
```

Profil Playwright persisten per layanan di home VM menyimpan cookie +
localStorage + IndexedDB (Telegram tt-data) sekaligus. Sekali user login
ke profil itu (scan QR / Turnstile / password SEKALI), sesi bertahan antar
run/hari/VM, dan cron memakai profil yang sama — tanpa perangkat lagi.
Telegram: profil sudah ada (32,9 MB, state QR per 11 Des 04:21 WIB),
tinggal scan QR sekali. X + pr.social: profil siap, tapi login pertama
tetap butuh proxy residensial QuanticData (list_proxies total 0, belum
diaktifkan user) karena IP VM datacenter ditolak. Tanpa proxy itu,
dua layanan tersebut tidak bisa dibuat bebas-perangkat secara sah.

## Files

- Tool: `~/workspace/tools/vm-escape/vm_escape.py`
- Session keeper: `~/workspace/tools/vm-escape/session_keeper.py`
- Persistent profiles: `~/workspace/tools/vm-escape/persistent_profile.py`
- Docs: `~/workspace/tools/vm-escape/README.md`

## v3 (12 Dec 2026): residential readiness + session capture

User asked for a more advanced tool to get past the pr.social Turnstile
block. The answer is NOT a CAPTCHA/Turnstile solver (never build/use
one) and not stealthier browsers (proven dead 8 Dec). The advanced
legitimate stack, now measurable:

```bash
python3 ~/workspace/tools/vm-escape/residential_check.py [--cache]
~/workspace/tools/scrapling-venv/bin/python ~/workspace/tools/vm-escape/session_capture.py capture prsocial|x
python3 ~/workspace/tools/vm-escape/session_capture.py import prsocial --from <storage-state.json>
python3 ~/workspace/tools/vm-escape/session_capture.py verify prsocial|x
python3 ~/workspace/tools/vm-escape/session_capture.py status
```

- `residential_check.py`: VM egress IP + datacenter/residential
  classification; QuanticData MCP registered/reachable; live
  `list_proxies` total. Verified 12 Dec 2026: egress is datacenter
  (Fastly AS394192, rotating IPs), MCP reachable, **proxies total 0** —
  residential read/scrape works, residential login does not until the
  user activates a QuanticData package/trial. Credentials from the MCP
  config are used only against its own endpoint, never printed.
  QuanticData `tools/list` is large and often truncated by the VM egress
  proxy, so the tool calls `list_proxies` directly.
- `session_capture.py`: export/import Playwright storage_state for a
  service profile (backup first, mode 600, refuses while another
  Chromium holds the profile — one session only), verify with one read
  request. Cookie values are never printed/logged, only names/status.
  Public-page HTTP 200 alone is not proof of login.
- `vm_escape.py route` for pr.social/X now includes
  `path_readiness_v3`: residential -> device -> session capture ->
  VM HTTP, each with live readiness. Telegram registry updated:
  persistent VM profile is logged in since 11 Dec 13:57 WIB; never open
  a second Telegram session.
- The one user step that unlocks residential login: activate
  QuanticData package/trial (list_proxies = 0). Then log in once from
  the VM through the residential IP into the persistent profile,
  capture the session, and later runs need no device and no Turnstile.
