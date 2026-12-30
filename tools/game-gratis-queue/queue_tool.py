#!/usr/bin/env python3
"""Jony Queue Tool — antrean game gratis penghasil cuan.

Alat bantu super cepat untuk:
- status semua game (angka terverifikasi terakhir + tanggalnya)
- hitung delta saldo antar laporan
- daftar aksi berikutnya per game (quest/klaim/cooldown)
- buat laporan Bahasa Indonesia siap kirim
- catat angka baru sesudah sesi browser selesai

Alat ini TIDAK memainkan game, TIDAK menghindari captcha, dan TIDAK
mengotomatiskan klik di dalam game. Pekerjaan di dalam game tetap
dikerjakan sesi browser cloud; alat ini mempercepat pelacakan,
penjadwalan klaim, dan laporan supaya tidak ada reward gratis terlewat.

Pakai:
  python3 queue_tool.py status
  python3 queue_tool.py next
  python3 queue_tool.py report
  python3 queue_tool.py update subterra subt=210.5 xp=58
  python3 queue_tool.py delta
"""
import json, sys, os
from datetime import datetime, timezone, timedelta

WIB = timezone(timedelta(hours=7))
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "state.json")

DEFAULT = {
    "updated": "2026-12-27 07:52 WIB",
    "games": {
        "pixels": {
            "name": "Pixels", "url": "https://play.pixels.xyz", "account": "xvvif",
            "status": "jalan",
            "metrics": {"coins": 6, "energi": 1000, "permata": 0, "reputation": 5.0},
            "target": "Reputation 2.000 + Ronin untuk withdraw PIXEL",
            "next": ["Cek kredit Daily Login 300 Coins",
                     "Quest 'Shoulda Wood-a': 3 Logs (hadiah 50 Coins)",
                     "Quest 'Welcome Back, Partner!' dan 'Welcome to Buck's Galore'",
                     "Klaim Stacked Tasks/mailbox/Offers bila ada"],
        },
        "subterra": {
            "name": "Subterra", "url": "https://subterra.run", "account": "celbab1111",
            "status": "jalan",
            "metrics": {"subt": 192.51, "xp": 52, "hashrate_hs": 1000,
                        "slot": "1/20", "energi_jam": 41,
                        "tin": "2/10", "coal": "2/8", "copper": "1/6"},
            "target": "Tin Miner (+1.800 H/s): Tin 10, Coal 8, Copper 6",
            "next": ["Klaim faucet tiap cooldown ±10 menit (5-10 SUBT)",
                     "Digging semua hit untuk Tin/Coal/Copper",
                     "Bonus harian + quest + mini-game gratis",
                     "Iklan gratis tonton selesai, tutup benar, tanpa CTA",
                     "Jaga energi miner (kunjungan <48 jam)"],
        },
        "gods": {
            "name": "Gods Unchained", "url": "https://godsunchained.com",
            "account": "InjuredDoomcaller", "status": "jalan (cek web)",
            "metrics": {"level": 0, "kartu": 140, "gods": 0.0, "fragments": 0.0},
            "target": "Gameplay di perangkat user (launcher resmi)",
            "next": ["Cek klaim/event gratis web", "Tutorial di launcher user"],
        },
        "bigtim": {
            "name": "Big Time / Open Loot", "url": "https://openloot.com",
            "account": "celbab1111", "status": "tertahan: Cloudflare blokir callback login Google",
            "metrics": {"bigtime": None, "gold_ticket": None},
            "target": "Login berhasil lalu cek saldo/klaim gratis",
            "next": ["Coba login Google sekali per run",
                     "Jangan verifikasi identitas/unggah ID"],
        },
        "parallel": {
            "name": "Parallel TCG", "url": "https://parallel.life",
            "account": "CELBAB1111", "status": "jalan (cek web)",
            "metrics": {"glints": 0, "rank": "UNRANKED", "battlepass_xp": "0/1000"},
            "target": "Login di dalam game untuk deck awal (perangkat user)",
            "next": ["Cek klaim/event gratis web", "Achievements 0/48"],
        },
        "gotchi": {
            "name": "Gotchi Battler", "url": "https://gotchibattler.com",
            "account": "-", "status": "tertahan: wajib wallet extension Ethereum",
            "metrics": {},
            "target": "Menunggu login Google/email/wallet bawaan",
            "next": ["Cek status berkala saja"],
        },
        "alien": {
            "name": "Alien Worlds", "url": "https://play.alienworlds.io",
            "account": "-", "status": "tertahan: buat akun WAX berbayar",
            "metrics": {},
            "target": "Menunggu bukti buat akun gratis",
            "next": ["Cek status berkala saja", "Jangan membayar"],
        },
    },
    "history": [
        {"when": "2026-12-26 20:35 WIB", "subterra_subt": 130.84, "pixels_coins": 6},
        {"when": "2026-12-27 02:11 WIB", "subterra_subt": 154.84, "pixels_coins": 6},
        {"when": "2026-12-27 07:52 WIB", "subterra_subt": 192.51, "pixels_coins": 6},
    ],
}

def load():
    if os.path.exists(STATE):
        with open(STATE) as f:
            return json.load(f)
    save(DEFAULT)
    return json.loads(json.dumps(DEFAULT))

def save(st):
    with open(STATE, "w") as f:
        json.dump(st, f, indent=2, ensure_ascii=False)

def now():
    return datetime.now(WIB).strftime("%Y-%m-%d %H:%M WIB")

def fmt_metrics(m):
    if not m:
        return "-"
    return ", ".join(f"{k}={v if v is not None else 'belum terverifikasi'}"
                     for k, v in m.items())

def cmd_status(st):
    print(f"STATUS ANTREAN GAME GRATIS — data {st['updated']}\n")
    for i, (key, g) in enumerate(st["games"].items(), 1):
        print(f"{i}. {g['name']} ({g['account']}) — {g['status']}")
        print(f"   {fmt_metrics(g['metrics'])}")
        print(f"   Target: {g['target']}")

def cmd_next(st):
    print("AKSI BERIKUTNYA (urut antrean, semua gratis):\n")
    for g in st["games"].values():
        print(f"[{g['name']}] {g['url']}")
        for a in g["next"]:
            print(f"  - {a}")

def cmd_delta(st):
    h = st["history"]
    print("DELTA SALDO TERVERIFIKASI:\n")
    for a, b in zip(h, h[1:]):
        d = b["subterra_subt"] - a["subterra_subt"]
        print(f"{a['when']} -> {b['when']}: Subterra {a['subterra_subt']} -> "
              f"{b['subterra_subt']} SUBT ({d:+.2f})")
    if len(h) >= 2:
        total = h[-1]["subterra_subt"] - h[0]["subterra_subt"]
        print(f"\nTotal sejak {h[0]['when']}: {total:+.2f} SUBT")

def cmd_report(st):
    print(f"**Laporan antrean game gratis — {now()}**\n")
    for i, g in enumerate(st["games"].values(), 1):
        print(f"{i}. **{g['name']}** ({g['account']}) — {g['status']}. "
              f"{fmt_metrics(g['metrics'])}. Target: {g['target']}.")

def cmd_update(st, args):
    if len(args) < 2:
        print("Pakai: update <game> kunci=nilai [kunci=nilai ...]")
        return
    key = args[0]
    if key not in st["games"]:
        print("Game tidak dikenal:", ", ".join(st["games"]))
        return
    g = st["games"][key]
    for pair in args[1:]:
        k, _, v = pair.partition("=")
        try:
            v = float(v)
            if v == int(v):
                v = int(v)
        except ValueError:
            pass
        old = g["metrics"].get(k)
        g["metrics"][k] = v
        print(f"{g['name']} {k}: {old} -> {v}")
    st["updated"] = now()
    st["history"].append({
        "when": now(),
        "subterra_subt": st["games"]["subterra"]["metrics"].get("subt"),
        "pixels_coins": st["games"]["pixels"]["metrics"].get("coins"),
    })
    save(st)
    print("Tersimpan:", STATE)

def main():
    st = load()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "status":
        cmd_status(st)
    elif cmd == "next":
        cmd_next(st)
    elif cmd == "delta":
        cmd_delta(st)
    elif cmd == "report":
        cmd_report(st)
    elif cmd == "update":
        cmd_update(st, sys.argv[2:])
    else:
        print(__doc__)

if __name__ == "__main__":
    main()
