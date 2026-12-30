#!/usr/bin/env python3
"""Penjaga sesi MAX anti-logout/hilang untuk pr.social.
Lapisan: 1) state persisten atomik + log bergilir, 2) cek publik profil MAX
+ halaman tugas MAX pr.social, 3) keepalive: run pr.social 30 menit wajib
membuka web.max.ru dan verifikasi login (sesi cloud tetap hangat),
4) pemulihan: login ulang nomor sama, kode panggilan/SMS dari user.
Tidak menyimpan cookie/password/token/kode. Jangan pernah logout MAX."""
import json, sys, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path
WIB = timezone(timedelta(hours=7))
BASE = Path(__file__).parent; STATE = BASE/"state"/"max.json"; LOG = BASE/"state"/"events.jsonl"
PROFIL = "https://max.ru/u/f9LHodD0cOKlOS7zmjKD3LPl6wKBtunPq-6sI5vtt-xbfQ32tgQLdj2v-v0"
def now(): return datetime.now(WIB).isoformat(timespec="seconds")
def load():
    if STATE.exists(): return json.loads(STATE.read_text())
    st={"akun":"Breoun Ndoll","nomor":"085647095387","venue":"cloud browser web.max.ru",
        "status":"login","tertaut_prsocial":"Works sejak 29 Des 14:15 WIB",
        "aturan":["jangan logout MAX","kode penautan di bio jangan dihapus",
                  "keepalive tiap run pr.social 30 menit: buka web.max.ru, verifikasi login",
                  "sesi hilang: login ulang nomor sama, kode dari user, jangan tebak/kirim ulang beruntun"],
        "terakhir_cek":None,"dibuat":now()}
    save(st); return st
def save(st):
    STATE.parent.mkdir(parents=True,exist_ok=True)
    t=STATE.with_suffix(".tmp"); t.write_text(json.dumps(st,ensure_ascii=False,indent=1)); t.replace(STATE)
def log(jenis,detail):
    LOG.parent.mkdir(parents=True,exist_ok=True)
    with LOG.open("a") as f: f.write(json.dumps({"at":now(),"jenis":jenis,"detail":detail},ensure_ascii=False)+"\n")
    lines=LOG.read_text().splitlines()[-500:]; LOG.write_text("\n".join(lines)+"\n")
def cek_publik():
    try:
        req=urllib.request.Request(PROFIL,headers={"User-Agent":"Mozilla/5.0"})
        with urllib.request.urlopen(req,timeout=15) as r: return r.status
    except Exception as e: return f"gagal: {e}"
def main():
    cmd=sys.argv[1] if len(sys.argv)>1 else "status"; st=load()
    if cmd=="status":
        print(f"MAX {st['akun']} {st['nomor']}: {st['status']} ({st['venue']})")
        print(f"  pr.social: {st['tertaut_prsocial']} | terakhir cek: {st['terakhir_cek']}")
        for a in st["aturan"]: print(f"  - {a}")
    elif cmd=="health":
        kode=cek_publik(); st["terakhir_cek"]=now(); save(st)
        log("health",f"profil publik HTTP {kode}")
        print(f"Profil MAX publik: HTTP {kode} | status tercatat: {st['status']}")
        print("Sesi cloud hanya bisa diverifikasi dari cloud browser (keepalive run 30 menit).")
    elif cmd=="catat":
        st["status"]=sys.argv[2]; st["terakhir_cek"]=now(); save(st)
        log("catat"," ".join(sys.argv[2:])); print(f"MAX -> {st['status']}")
    elif cmd=="pulih":
        print("Pemulihan sesi MAX:\n1. Muat ulang web.max.ru sekali, cek benar logout atau macet.\n"
              "2. Login ulang nomor 085647095387 (+62), lewati cek robot.\n"
              "3. Minta kode ke user (6 digit terakhir penelepon / SMS / chat Confirmation codes), masukkan sekali.\n"
              "4. Verifikasi profil Breoun Ndoll tampil, cek pr.social MAX tetap Works.\n"
              "5. Catat: guard_max.py catat login. Gagal: berhenti, laporkan, jangan kirim ulang beruntun.")
    else: print(__doc__)
if __name__=="__main__": main()
