#!/usr/bin/env python3
"""Detektor pin v2: geometri heks HQ + ikon putih padat + ekonomi cepat.
Kendala: centroid filter menempel garis wilayah/UI/air; ikon berputar tiap laga.
Solusi: kandidat hanya di ring heks sekitar HQ, wajib ikon putih padat di tengah,
klaster besar UI ditolak, Derrick dikenali ikon paling padat biaya 50.
"""
HEX_OFFSETS=[(0,-75),(-78,-37),(78,-37),(-78,37),(0,75),(78,37)]
def candidates(hq):
    return [(hq[0]+dx,hq[1]+dy) for dx,dy in HEX_OFFSETS]
def score_pin(white_density, cluster_size, dist_to_hex):
    if cluster_size>140: return -1  # UI besar
    if white_density<0.15: return -1  # air/garis wilayah, tanpa ikon
    return white_density*100-dist_to_hex*0.5
def ekonomi(koin, detik, derrick_count, pins):
    """pins [(x,y,cost,is_derrick)] -> pin dipilih strategi ekonomi cepat."""
    if detik<25 or derrick_count<3:
        d=[p for p in pins if p[3] and p[2]<=koin]
        if d: return d[0]
    murah=[p for p in pins if p[2]==50 and p[2]<=koin-50] or [p for p in pins if p[2]<=koin]
    if koin>150 and pins: return min(pins,key=lambda p:p[1])
    return min(murah,key=lambda p:p[1]) if murah else None
if __name__=="__main__":
    print(candidates((945,628)))
    print(score_pin(0.4,60,5), score_pin(0.02,60,5), score_pin(0.4,300,5))
    pins=[(945,553,80,False),(867,592,50,True),(1021,591,50,False)]
    print(ekonomi(120,10,1,pins), ekonomi(200,60,4,pins))
