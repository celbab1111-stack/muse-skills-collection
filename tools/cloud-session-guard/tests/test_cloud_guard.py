#!/usr/bin/env python3
"""Uji simulasi penjaga sesi cloud di folder data sementara."""
import fcntl, json, os, subprocess, sys, tempfile
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "cloud_guard.py"
fails = []

def run(env, *args):
    r = subprocess.run([sys.executable, str(TOOL), *args],
                       capture_output=True, text=True, env=env)
    return r.returncode, (json.loads(r.stdout) if r.stdout.strip().startswith("{") else r.stdout)

def check(name, cond):
    print(("LOLOS " if cond else "GAGAL ") + name)
    if not cond:
        fails.append(name)

with tempfile.TemporaryDirectory() as td:
    env = {**os.environ, "CLOUD_GUARD_DATA": td}
    # 1. login sehat, tanpa alert
    rc, out = run(env, "record-check", "telegram-default-cloud", "logged_in", "--detail", "simulasi")
    check("login tercatat tanpa alert", rc == 0 and out["alert"] is False and out["health_score"] == 100)
    # 2. anti-flap: QR pertama belum alert
    rc, out = run(env, "record-check", "telegram-default-cloud", "qr")
    check("QR pertama anti-flap (belum alert)", out["alert"] is False and out["transition"] == "logged_in->qr")
    # 3. QR kedua berurutan: alert terkonfirmasi
    rc, out = run(env, "record-check", "telegram-default-cloud", "qr")
    check("QR kedua alert terkonfirmasi", out["alert"] is True)
    # 4. QR ketiga: tidak alert ulang
    rc, out = run(env, "record-check", "telegram-default-cloud", "qr")
    check("QR ketiga tidak alert ulang", out["alert"] is False)
    # 5. pulih
    rc, out = run(env, "record-check", "telegram-default-cloud", "logged_in")
    check("pulih tercatat", out["recovered"] is True and out["consecutive_bad"] == 0)
    # 6. X 403 bukan logout: tidak menaikkan buruk, tidak alert
    run(env, "record-check", "x-default-cloud", "logged_in")
    rc, out = run(env, "record-check", "x-default-cloud", "blocked_403")
    check("403 netral, bukan logout", out["alert"] is False and out["consecutive_bad"] == 0 and out["health_score"] == 60)
    rc, out = run(env, "record-check", "x-default-cloud", "blocked_403")
    check("403 berulang tetap tidak alert login", out["alert"] is False)
    # 7. profil kosong diam walau QR berulang
    for _ in range(3):
        rc, out = run(env, "record-check", "telegram-akun2-cloud", "qr")
    check("profil kosong mode diam", out["alert"] is False)
    # 8. kunci anti-cek-paralel per profil
    lock_path = Path(td) / ".check-Default.lock"
    with lock_path.open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        rc, out = run(env, "record-check", "telegram-default-cloud", "logged_in")
        check("cek paralel ditolak kunci", rc == 3 and out["result"] == "SKIP_PARALLEL")
    # 9. rencana sosmed planned-silent: tidak alert walau logged_out berulang
    for sid in ["instagram-rettyi546-cloud", "tiktok-cloud",
                "youtube-muhamadshobirin-cloud", "facebook-cloud",
                "threads-cloud", "discord-cloud"]:
        for _ in range(3):
            rc, out = run(env, "record-check", sid, "logged_out")
        check(f"rencana {sid} diam tanpa alert", rc == 0 and out["alert"] is False)
    # 10. status/health/history jalan; rencana tampil sebagai RENCANA
    rc, out = run(env, "status")
    check("status jalan + rencana tampil", rc == 0 and "telegram-default-cloud" in out
          and out.count("RENCANA ") == 6 and "@rettyi546" in out
          and "@MuhamadShobirin-gi6zv" in out)
    rc, out = run(env, "health"); check("health jalan", rc == 0 and out["overall_health"] is not None)
    rc, out = run(env, "history", "--limit", "5"); check("history jalan", rc == 0 and "ALERT" not in out.splitlines()[-1])

print("HASIL:", "SEMUA LOLOS" if not fails else f"{len(fails)} GAGAL: {fails}")
sys.exit(1 if fails else 0)
