#!/usr/bin/env python3
"""Penjaga profil anti-hilang: cek URL profil publik masih hidup.
Tanpa kredensial, tanpa login, hanya GET publik. Keluar 0 bila semua hidup."""
import json, sys, urllib.request
from datetime import datetime, timezone

PROFILES = [
    {"nama": "LinkedIn", "url": "https://www.linkedin.com/in/muhamad-shobirin-9368a8458/"},
    {"nama": "Perle (lowongan)", "url": "https://ats.rippling.com/perle/jobs/6e1d2690-11c9-4f78-a3bc-c9681112e3b3"},
    {"nama": "RWS TrainAI (lowongan)", "url": "https://jobs.lever.co/rws/2d8e7adc-bc50-4f56-8294-34b84cacd859"},
    {"nama": "Freelancer.com @muhamads561", "url": "https://www.freelancer.com/u/muhamads561"},
]

def cek(p):
    req = urllib.request.Request(p["url"], headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return {"nama": p["nama"], "url": p["url"], "status": r.status, "hidup": r.status < 400}
    except urllib.error.HTTPError as e:
        # 403/999 dari anti-bot = halaman ada, bukan hilang
        return {"nama": p["nama"], "url": p["url"], "status": e.code, "hidup": e.code in (401,403,405,429,999)}
    except Exception as e:
        return {"nama": p["nama"], "url": p["url"], "status": str(e), "hidup": False}

if __name__ == "__main__":
    hasil = [cek(p) for p in PROFILES]
    print(json.dumps({"waktu_utc": datetime.now(timezone.utc).isoformat(), "hasil": hasil}, indent=1))
    sys.exit(0 if all(h["hidup"] for h in hasil) else 1)
