#!/usr/bin/env python3
"""Alas del Vendaval latency optimizer.
Masalah: cloud 5-15 dtk/klik (screenshot+deteksi ulang tiap klik).
Solusi: prediksi posisi pin berikutnya dari pola ring, klik batch tanpa
screenshot di antara, screenshot hanya tiap N klik untuk koreksi drift.
Pin ring terbukti: 6 pin mengelilingi markas, jarak antar pin ~77-88px
horizontal, ~71-87px vertikal (1920x959). Sesudah deploy, pin baru muncul
di sekeliling bangunan baru dengan offset serupa.
"""
RING = [  # offset relatif dari pusat markas, dari 2 laga terverifikasi
    ("N", 0, -142), ("NW", -77, -106), ("NE", 77, -106),
    ("SW", -77, -25), ("SE", 77, -25), ("S", 0, 17),
]
COST_ORDER = [50, 50, 70, 80, 80, 50]  # Derrick dulu, termurah berikutnya

def predict_pins(hq_x, hq_y, scale=1.0):
    return [(name, round(hq_x + dx*scale), round(hq_y + dy*scale))
            for name, dx, dy in RING]

def batch_plan(hq_x, hq_y, gold_start=60, seconds=180):
    """Rencana klik batch: tanpa screenshot antar klik, koreksi tiap 4 klik."""
    plan, gold, t = [], gold_start, 0
    income = 1.5  # emas/dtk dasar; +3/dtk sesudah Derrick
    pins = predict_pins(hq_x, hq_y)
    i = 0
    while t < seconds and i < 24:
        cost = COST_ORDER[i % len(COST_ORDER)]
        if gold < cost:
            wait = (cost - gold) / income
            t += wait; gold = cost
        name, x, y = pins[i % len(pins)]
        plan.append({"t": round(t,1), "pin": name, "x": x, "y": y,
                     "cost": cost, "screenshot": i % 4 == 0})
        gold -= cost
        if i == 0: income = 4.5  # Derrick aktif
        t += 2  # jeda klik batch, bukan 5-7 dtk
        gold += income * 2
        i += 1
    return plan

if __name__ == "__main__":
    for p in batch_plan(945, 700):
        print(p)
    print("total deploy rencana:", len(batch_plan(945, 700)))

# ATURAN FINAL TERUJI 21 Des (6 laga 2W-4L):
# 1) 8 klik pertama pin ring markas (pertahanan)
# 2) spam pin depan rotasi 6-8 pin interval 2,7-3,7 dtk
# 3) deploy TANPA BERHENTI sampai timer 0 (172 dtk)
# 4) koin sisa akhir <100; menumpuk = klik meleset, koreksi pin
# 5) Pillbox belakang maks 1-2 awal
# 6) lawan Daya >=39% hampir pasti kalah; maksimalkan vs setara
