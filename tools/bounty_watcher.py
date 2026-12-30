#!/usr/bin/env python3
"""Bounty watcher — hitung mundur deadline + cek status file entri make.fun.

Tidak menyentuh kredensial dan tidak submit apa pun. Hanya membaca:
  - deadline yang sudah terverifikasi dari GOAL.md / MEMORY.md
  - keberadaan file: draft, bundle, submission id di ~/workspace/makefun/
Pakai: python3 bounty_watcher.py
       python3 bounty_watcher.py --json
"""
import os, json
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

WIB = ZoneInfo("Asia/Jakarta")
MAKEFUN = os.path.expanduser("~/workspace/makefun")

# Deadline terverifikasi (WIB). Jangan diubah tanpa cek kit / GOAL.md.
BOUNTIES = [
    {"id": "bring-the-humans-01", "hadiah": "$1.000 (100 tempat, $250 juara 1)",
     "deadline_wib": "2026-11-17 01:00", "hasil": "2026-12-02",
     "status": "SUDAH SUBMIT 16 Nov 16:13 WIB. Submission 01a1e3a2-27a7-7795-82bd-fc91ac73d076 (referral 2r91c333). Tinggal tunggu hasil.",
     "files": ["bring-humans-draft", "bring-the-humans-01-kit"]},
    {"id": "threejs-fps-02", "hadiah": "$1.000 (10 tempat)",
     "deadline_wib": "2026-11-17 04:30", "hasil": "2026-12-01 16:40 WIB",
     "status": "SUDAH SUBMIT 15 Nov 10:08 WIB. Submission 01a1dd2d-1d5a-76ed-a447-328380137a87 (Breakwater). Tinggal tunggu hasil.",
     "files": ["threejs-entry"]},
    {"id": "token-radar-01", "hadiah": "$1.325 (10 tempat, $1.000 juara 1)",
     "deadline_wib": "2026-12-14 17:00", "hasil": "2026-12-28 22:10 UTC",
     "status": "SUDAH SUBMIT 30 Nov ~03:00 WIB (round 2, commit af9f559). Submission 01a228e4-59c6-71b1-9dfe-60cbe5fe8114, lolos semua validity check. Dashboard 226 baris terverifikasi. Tinggal tunggu hasil.",
     "files": ["token-radar-entry"]},
    {"id": "agency-poem-01", "hadiah": "$250 (top 100 share)",
     "deadline_wib": "2026-11-15 16:00", "hasil": "2026-11-29 17:10 UTC",
     "status": "SUDAH SUBMIT 15 Nov 02:30 UTC (akun solo @sage-koala-25, chat lain). Submission 01a1dd0a-e1be-7663-bde6-247ae74a42a9.",
     "files": ["agency-poem-entry"]},
]

def main(as_json=False):
    now = datetime.now(WIB)
    out = {"now_wib": now.strftime("%Y-%m-%d %H:%M WIB"), "bounties": []}
    for b in BOUNTIES:
        dl = datetime.strptime(b["deadline_wib"], "%Y-%m-%d %H:%M").replace(tzinfo=WIB)
        delta = dl - now
        hours = delta.total_seconds() / 3600
        if hours < 0:
            sisa = f"LEWAT {abs(hours):.1f} jam lalu (tutup)"
        elif hours < 24:
            sisa = f"⚠️ {hours:.1f} JAM LAGI"
        elif hours < 72:
            sisa = f"{hours/24:.1f} hari lagi"
        else:
            sisa = f"{hours/24:.1f} hari lagi"
        files_ok = {f: os.path.exists(os.path.join(MAKEFUN, f)) for f in b["files"]}
        item = {**b, "sisa": sisa, "sisa_jam": round(hours, 1), "files_ada": files_ok}
        out["bounties"].append(item)
        if not as_json:
            print(f"\n== {b['id']} — {b['hadiah']} ==")
            print(f"   Deadline: {b['deadline_wib']} WIB  |  Sisa: {sisa}  |  Hasil: {b['hasil']}")
            print(f"   Status: {b['status']}")
            print(f"   File: " + ", ".join(f"{k}={'ada' if v else 'HILANG'}" for k, v in files_ok.items()))
    if as_json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        print(f"\nDicek: {out['now_wib']}")

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    main(a.json)
