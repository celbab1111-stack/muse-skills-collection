#!/usr/bin/env python3
"""SunCrown doctor: diagnose why login stalls in the VM and pick the route.

Verified 12 Dec 2026: the SunCrown email login form fills fine in the cloud
browser, but Cloudflare "Verify you are human" fails repeatedly from the
VM's rotating datacenter egress (Fastly). Raw fetch from the VM is HTTP 200,
so reading works; logging in does not. This tool re-checks every legitimate
egress route and fails closed instead of retrying the blocked path blindly:

  1. VM direct        - read only (login blocked by Cloudflare)
  2. Phone egress     - user's phone as residential proxy (EGRESS_PROXY)
  3. QuanticData      - residential proxies (login needs proxies_total > 0)
  4. Device browser   - home IP, login once there, then play/capture session

No CAPTCHA/Turnstile solver, no credential guessing, no secrets printed.
"""
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

HOME = Path.home()
URL = "https://suncrown.tapegame.org/?inv=zfy9s4bf&lang=en"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "Chrome/120 Safari/537.36"}


def run(cmd, timeout=60):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()
    except Exception as e:  # noqa: BLE001 - report, never crash the doctor
        return 1, "", f"{type(e).__name__}: {e}"


def site_fetch():
    req = urllib.request.Request(URL, headers=UA, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            body = r.read(200_000).decode("utf-8", "replace")
            return {"status": r.status,
                    "invite_banner": "Hayoloh" in body,
                    "bytes_read": len(body)}
    except Exception as e:  # noqa: BLE001
        return {"status": None, "error": f"{type(e).__name__}: {e}"}


def main():
    report = {"url": URL, "site_fetch_vm": site_fetch()}

    rc, out, _ = run(["python3", str(HOME / "workspace/tools/vm-escape/vm_escape.py"),
                      "route", URL, "--task", "login"])
    try:
        route = json.loads(out)
        report["vm_escape_route"] = {
            "known_block": route.get("known_block"),
            "recommended_route": route.get("recommended_route"),
        }
    except Exception:  # noqa: BLE001
        report["vm_escape_route"] = {"error": "route output tidak terbaca", "rc": rc}

    rc, out, _ = run(["python3", str(HOME / "workspace/tools/datacenter-ip-escape/egress_check.py")])
    report["egress"] = out.splitlines() if out else [f"egress_check rc={rc}"]
    report["egress_proxy_set"] = bool(os.environ.get("EGRESS_PROXY"))

    rc, out, _ = run(["python3", str(HOME / "workspace/tools/datacenter-ip-escape/phone_proxy_check.py")],
                     timeout=45)
    report["phone_proxy"] = out or f"phone_proxy_check rc={rc}"
    report["phone_proxy_ready"] = "http=200" in out

    rc, out, _ = run(["python3", str(HOME / "workspace/tools/vm-escape/residential_check.py"),
                      "--cache"], timeout=90)
    try:
        res = json.loads(out)
        report["residential"] = {
            "vm_classification": res.get("vm_egress", {}).get("classification"),
            "quanticdata_proxies_total": res.get("quanticdata", {}).get("proxies_total"),
            "residential_ready": res.get("residential_ready"),
        }
    except Exception:  # noqa: BLE001
        report["residential"] = {"error": "residential_check tidak terbaca", "rc": rc}

    if report["phone_proxy_ready"]:
        decision = ("phone_egress",
                    "Proxy HP hidup: login dari VM lewat EGRESS_PROXY (IP rumah), "
                    "verifikasi egress dulu (fail-closed), lalu profil persisten.")
    elif report.get("residential", {}).get("residential_ready"):
        decision = ("quanticdata_residential",
                    "Proxy residensial aktif: login sekali dari VM lewat IP "
                    "residensial ke profil persisten, tangkap sesi.")
    else:
        decision = ("device_browser",
                    "Login sekali di browser perangkat (IP rumah, Cloudflare "
                    "lolos), kerjakan tutorial/klaim/tugas gratis di sana; "
                    "jangan retry checkbox di cloud (IP datacenter). "
                    "VM tetap untuk baca/pantau. Jalur VM-penuh terbuka bila "
                    "proxy HP dinyalakan atau QuanticData diaktifkan.")
    report["decision"] = {"route": decision[0], "why": decision[1]}
    report["hard_limits"] = [
        "Tidak ada pemecah CAPTCHA/Turnstile.",
        "Tidak connect wallet, tidak sign, tidak bayar/top-up.",
        "Satu sesi live per akun; jangan buka sesi kedua.",
    ]
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
