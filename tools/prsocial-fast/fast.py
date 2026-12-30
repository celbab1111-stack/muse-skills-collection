#!/usr/bin/env python3
"""prsocial-fast: perencana antrean + pencatat keadaan untuk run pr.social cloud.
Alat pendamping di VM; TIDAK hidup di dalam cloud browser (tidak bisa dipasangi
software custom). Ia menyiapkan antrean ringkas agar agen cloud melangkah lebih sedikit.
"""
import json, sys, time
from datetime import datetime, timezone, timedelta
from pathlib import Path

WIB = timezone(timedelta(hours=7))
ROOT = Path(__file__).parent
STATE = ROOT / "state" / "state.json"
PRIORITY = {"premium": 0, "tiktok": 1, "instagram": 2, "x": 3, "telegram": 4}
ALLOWED = {"follow", "like", "join", "view"}  # view hanya Telegram bukti asli
FORBIDDEN = {"post", "quote", "repost", "comment", "reply", "share"}

DEFAULT_STATE = {
    "saldo": 0.1481, "all": 666, "paid": 655, "on_review": 7,
    "on_review_usd": 0.0133, "rejected": 3,
    "cooldown_instagram_until": "2026-12-29T16:00:00+07:00",
    "slot_habis": {}, "slot_habis_tasks": [], "runs": [],
    "instagram_batch_max": 10,
    "instagram_batch_reason": "Try Again Later 29 Des 10:00 WIB; batch 20 terlalu agresif, turun ke 10 sesudah cooldown 16:00 WIB",
    "x_pattern": "Hanya kerjakan X bila modal Start membuktikan cek otomatis tanpa membuka x.com; x.com 403 di cloud sejak 18 Des, tugas yang butuh x.com dilewati",
    "tiktok_fallback": "Bila login TikTok cloud tetap 403: user login manual sekali sebagai @rin85o di cloud browser itu (Google tersimpan), sesudahnya sesi tersimpan; jangan duplikasi tugas browser yang sedang jalan",
}

def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return dict(DEFAULT_STATE)

def save_state(s):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(s, ensure_ascii=False, indent=1))

def plan(tasks, now=None, slot_full=None):
    """tasks: [{net, action, usd, name, manual?, paid_required?, is_new?,
    xcom_required?, auto_check_without_xcom?}] -> antrean terurut.
    Urutan: Premium > TikTok > Instagram > X > Telegram; di dalam jaringan:
    tugas baru dulu, lalu bayaran tertinggi. Slot habis (slot_full / state
    run ini) tidak dicoba berulang. Instagram maks 10/run sesudah cooldown.
    X hanya bila cek otomatis terbukti tanpa x.com."""
    now = now or datetime.now(WIB)
    st = load_state()
    cd = st.get("cooldown_instagram_until")
    cd_until = datetime.fromisoformat(cd) if cd else None
    full = {(str(n).lower(), str(x).lower()) for n, x in (slot_full or [])}
    full |= {(str(t.get("net","")).lower(), str(t.get("name","")).lower())
             for t in tasks if t.get("slot_full")}
    seen, keep, skip = set(), [], []
    for t in tasks:
        key = (str(t.get("net","")).lower(), str(t.get("name","")).lower())
        act = str(t.get("action", "")).lower()
        if key in seen:
            skip.append((t, "duplikat dalam run sama")); continue
        seen.add(key)
        if key in full:
            skip.append((t, "slot habis run ini, jangan coba ulang")); continue
        if act in FORBIDDEN or act not in ALLOWED:
            skip.append((t, "aksi dilarang")); continue
        if t.get("paid_required"):
            skip.append((t, "Premium berbayar/deposit, laporkan persis" if t["net"]=="premium" else "berbayar/deposit")); continue
        if t["net"] == "instagram" and cd_until and now < cd_until:
            skip.append((t, f"cooldown s.d. {cd_until:%H:%M} WIB")); continue
        if t["net"] == "x" and (t.get("xcom_required") or not t.get("auto_check_without_xcom")):
            skip.append((t, "X butuh x.com (403 cloud) / cek otomatis tanpa x.com belum terbukti di modal")); continue
        if t.get("manual") and t["net"] != "telegram":
            skip.append((t, "Premium manual/aplikasi baru, laporkan persis" if t["net"]=="premium" else "screenshot manual tanpa bukti")); continue
        keep.append(t)
    keep.sort(key=lambda t: (PRIORITY.get(t["net"], 9),
                             0 if t.get("is_new") else 1,
                             -float(t.get("usd", 0))))
    ig_max = int(st.get("instagram_batch_max", 10)); ig = 0; capped = []
    for t in keep:
        if t["net"] == "instagram":
            ig += 1
            if ig > ig_max:
                skip.append((t, f"batch Instagram maks {ig_max}/run (anti Try Again Later)")); continue
        capped.append(t)
    return capped, skip

def record(run):
    """run: {saldo, all, paid, on_review, on_review_usd, slot_habis:{net:n},
    cooldown_instagram_until?} -> simpan + delta."""
    st = load_state()
    delta = {k: round(run[k] - st[k], 4) for k in
             ("saldo", "all", "paid", "on_review") if k in run and k in st}
    for k, v in run.items():
        if k == "slot_habis_tasks":
            cur = {(x.get("net"), x.get("name")) for x in st.get("slot_habis_tasks", [])}
            for x in v:
                if (x.get("net"), x.get("name")) not in cur:
                    st.setdefault("slot_habis_tasks", []).append(x)
            st["slot_habis_tasks"] = st["slot_habis_tasks"][-200:]
        elif k == "slot_habis":
            for net, n in v.items():
                st["slot_habis"][net] = st["slot_habis"].get(net, 0) + n
        else:
            st[k] = v
    st["runs"].append({"at": datetime.now(WIB).isoformat(timespec="seconds"),
                       **{k: run[k] for k in run if k != "slot_habis"}})
    st["runs"] = st["runs"][-50:]
    save_state(st)
    return delta

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "state"
    t0 = time.perf_counter()
    if cmd == "plan":
        tasks = json.loads(Path(sys.argv[2]).read_text())
        keep, skip = plan(tasks)
        for i, t in enumerate(keep, 1):
            print(f"{i}. [{t['net']}] {t['action']} {t.get('name','')} ${t.get('usd',0)}")
        for t, why in skip:
            print(f"LEWATI [{t['net']}] {t.get('name','')}: {why}")
    elif cmd == "record":
        print("delta:", record(json.loads(sys.argv[2])))
    elif cmd == "template":
        print((ROOT / "template-cloud.md").read_text())
    else:
        print(json.dumps(load_state(), ensure_ascii=False, indent=1))
    print(f"# {cmd} {1000*(time.perf_counter()-t0):.1f} ms", file=sys.stderr)
