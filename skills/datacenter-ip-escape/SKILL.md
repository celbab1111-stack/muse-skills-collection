---
name: datacenter-ip-escape
description: Build and route tools so websites do not block the VM datacenter IP. Diagnose IP-based blocks (403, Turnstile token 0, bot walls) and choose a working egress: direct VM, Tailscale exit node on the user's own device (residential IP), residential proxy, device browser, persistent profile session capture, or official API. Use whenever a site blocks, challenges, or rate-limits automation from the VM/cloud browser, and when building any tool that must reach such sites.
version: "1.0.0"
---

# datacenter-ip-escape

## Core truth (verified 8-11 Dec 2026)
Stealth/fingerprint skills do NOT fix a datacenter-IP block. Playwright-stealth,
nodriver, and Scrapling solve_cloudflare all failed pr.social Turnstile from the
VM (token stayed 0); X returns 403 from cloud. The fix is the egress IP or the
session, not the browser fingerprint. Never re-test stealth blindly.

## Egress routes, in order
1. **Official API / session-cookie HTTP** — cheapest. Capture the endpoint once
   from a logged-in device session (HAR/network), then call it from the VM.
2. **Persistent profile** — log in once (device/QR/Turnstile once), reuse the
   saved profile in the VM (Telegram proven). See vm-escape skill.
3. **User device as egress proxy** — best free residential egress. Muse's
   built-in Tailscale connector does NOT offer exit-node selection, so the
   user's device must run a small SOCKS5/HTTP proxy reachable via the tailnet
   (or the device browser route below); VM routes only tool/browser traffic
   through it, everything else stays direct.
   Fail closed: verify egress IP differs from VM IP before launching, abort if
   the tunnel is down instead of leaking the datacenter IP.
4. **Residential proxy** — QuanticData read-only proven for X; paid pools only
   when reward > cost. Never for login/posting unless user approves.
5. **Device browser** — Chrome extension, home IP + saved login. Last resort
   for Turnstile/QR/posting.

## Build rules for new tools
- Every tool gets `--proxy` / `EGRESS_PROXY` support and a preflight egress
  check: `python3 ~/workspace/tools/datacenter-ip-escape/egress_check.py`
- One profile, one live session; never parallel sessions on one account.
- Rate-limit like a human; respect site rules; no CAPTCHA/Turnstile solvers,
  no credential guessing, no secrets in code/logs/memory.
- Diagnose first: `vm_escape.py check <url>` + registry of verified blocks.

## Related skills already installed
vm-escape, prsocial-vm-browser, browser-automation, agent-browser,
scrapling-official, tailscale.
