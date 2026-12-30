#!/usr/bin/env python3
"""Ekonomi maksimal segala sisi Alas del Vendaval.
Arena: Derrick 50 -> +15/5dtk = 3/dtk, balik modal 17dtk, sesudahnya murni untung.
Base regen ~1.5/dtk. 4 Derrick = 12/dtk + base = deploy 50 tiap ~4dtk.
Deck biaya 50/80/50/70/80/50 rata 63; pin 50 = deploy 60% lebih sering dari 80.
Daya 42% -> 1 Berlian/win; 100% -> 2/win. Upgrade hijau +1%/level butuh 400 shard Lv8->9.
Sumber gratis: Hadiah harian iklan (Berlian+shard), toko Emas 500, Arsip iklan,
rekrutasi frag, chest iklan, Kemenangan Pertama 5000 Emas, Pas gratis, surat, misi.
"""
def arena_income(derrick): return 1.5 + derrick*3.0
def deploy_interval(derrick, cost=50): return cost/arena_income(derrick)
def derrick_payback(): return 50/3.0
def upgrade_priority(shards): return sorted(shards.items(), key=lambda x:-x[1])
if __name__=="__main__":
    for d in range(7): print(f"Derrick {d}: income {arena_income(d)}/dtk deploy50 tiap {deploy_interval(d):.1f}dtk")
    print("balik modal Derrick", round(derrick_payback(),1), "dtk")
    print(upgrade_priority({"Pillbox":286,"Derrick":252}))

# Target menang konsisten 30 Des: Derrick >=4 sebelum detik 60 (income 13.5/dtk),
# deploy total >=15/laga, koin sisa <100, Teknologi hanya panel boost terdeteksi.
TARGET = {"derrick_min":4, "deploy_min":15, "koin_sisa_max":100, "derrick_detik":60}
