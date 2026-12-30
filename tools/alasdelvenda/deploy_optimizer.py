#!/usr/bin/env python3
"""Alas del Vendaval deploy optimizer — rotasi manual cepat & tangkas.

Fakta arena terverifikasi 20 Des 2026:
- Emas mulai 60, regen ~7.5/5dtk; Derrick +15/5dtk sesudah ter-deploy.
- Biaya: Infanteri 50, Derrick 50, Pillbox 50, Flak 70, Tank 80, Rocketeer 80.
- Deploy = klik sekali tepat tengah ikon unit mengelilingi markas.
  Klik arena/markas = zoom-out, ikon bergeser (penyebab kalah).
"""
import argparse, json

UNITS = {
    "derrick":    {"cost": 50, "role": "ekonomi +15 Emas/5dtk", "icon": "kiri-bawah markas"},
    "pillbox":    {"cost": 50, "role": "pertahanan HP2814 ATK150", "icon": "depan markas"},
    "infanteri":  {"cost": 50, "role": "anti-menara", "icon": "samping markas"},
    "flak":       {"cost": 70, "role": "anti-udara/gerombolan", "icon": "belakang markas"},
    "tank":       {"cost": 80, "role": "inti HP1414 ATK141", "icon": "depan markas"},
    "rocketeer":  {"cost": 80, "role": "udara anti-tank", "icon": "belakang markas"},
}
COUNTER = {
    "tank": "rocketeer + tank (damage fokus)",
    "udara": "flak segera",
    "gerombolan": "flak + pillbox",
    "menara": "infanteri di belakang tank",
    "derrick_lawan": "rocketeer serang ekonomi lawan",
}
ROTATION = ["derrick", "tank", "pillbox", "rocketeer", "flak", "tank",
            "infanteri", "pillbox", "rocketeer", "tank", "flak", "pillbox"]

def plan(seconds=180, enemy_air=False):
    gold, t, steps, derrick_out = 60.0, 0, [], False
    rot = list(ROTATION)
    if enemy_air:
        rot.insert(1, "flak")
    idx = 0
    while t <= seconds and idx < len(rot) * 3:
        unit = rot[idx % len(rot)]
        cost = UNITS[unit]["cost"]
        if gold >= cost:
            steps.append({"detik": t, "deploy": unit, "biaya": cost,
                          "emas_sisa": round(gold - cost), "ikon": UNITS[unit]["icon"]})
            gold -= cost
            if unit == "derrick":
                derrick_out = True
            idx += 1
        else:
            t += 5
            gold += 7.5 + (15 if derrick_out else 0)
    return steps

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--detik", type=int, default=180)
    ap.add_argument("--lawan-udara", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    steps = plan(a.detik, a.lawan_udara)
    if a.json:
        print(json.dumps({"rencana": steps, "counter": COUNTER}, ensure_ascii=False, indent=1))
        return
    print("ROTASI DEPLOY MANUAL — klik ikon, JANGAN klik arena")
    for s in steps:
        print(f"t+{s['detik']:>3}dtk  {s['deploy']:<10} biaya {s['biaya']}  "
              f"sisa Emas {s['emas_sisa']:>3}  ikon: {s['ikon']}")
    print("\nCOUNTER:", "; ".join(f"{k} -> {v}" for k, v in COUNTER.items()))
    print(f"\nTotal deploy {len(steps)} unit dalam {a.detik} detik; "
          "Emas tidak pernah menganggur di atas 80.")

if __name__ == "__main__":
    main()
