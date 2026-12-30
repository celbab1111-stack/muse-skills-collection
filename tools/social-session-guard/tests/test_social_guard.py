#!/usr/bin/env python3
"""Uji kerangka penjaga sesi sosmed dengan profil dummy di folder sementara."""
import fcntl, json, os, subprocess, sys, tempfile, time
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "social_guard.py"
passed = failed = 0

def run(root, *args, extra_env=None):
    env = {**os.environ, "SOCIAL_GUARD_ROOT": str(root),
           "SOCIAL_GUARD_BACKUP_ROOT": str(root) + "-backup",
           "SOCIAL_GUARD_CLOUD_REGISTRY": str(root) + "-no-cloud-registry.json"}
    if extra_env:
        env.update(extra_env)
    r = subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, text=True, env=env)
    try:
        return r.returncode, json.loads(r.stdout)
    except Exception:
        return r.returncode, {"raw": r.stdout, "err": r.stderr}

def check(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1; print(f"PASS {name}")
    else:
        failed += 1; print(f"FAIL {name} {extra}")

with tempfile.TemporaryDirectory(prefix="social-guard-dummy-") as td:
    root = Path(td)
    # init dua akun dummy
    rc, a = run(root, "init-account", "instagram", "dummy_satu")
    check("init dummy instagram", rc == 0 and a["result"] == "OK" and a["home"] == "vm", str(a))
    rc, b = run(root, "init-account", "tiktok", "dummy_dua")
    check("init dummy tiktok", rc == 0 and b["result"] == "OK", str(b))
    rc, lst = run(root, "list")
    check("list 2 akun dummy", len(lst) == 2, str(lst))

    d1 = root / "instagram-dummy_satu"
    # backup ditolak sebelum login terverifikasi / profil kosong
    rc, r = run(root, "backup", "instagram-dummy_satu")
    check("backup ditolak sebelum login", r["result"] == "REFUSED", str(r))
    # isi profil dummy seolah sesi login
    (d1 / "profile" / "Default").mkdir(parents=True, exist_ok=True)
    (d1 / "profile" / "Default" / "Cookies").write_text("dummy-cookie-session")
    (d1 / "profile" / "Local State").write_text("{}")
    rc, r = run(root, "record-state", "instagram-dummy_satu", "logged_in", "--detail", "dummy")
    check("record logged_in", r["result"] == "RECORDED", str(r))
    rc, r = run(root, "backup", "instagram-dummy_satu")
    check("snapshot dummy ok", r["result"] == "OK" and r["files"] >= 2, str(r))
    rc, r = run(root, "test-restore", "instagram-dummy_satu")
    check("test-restore salinan ok", r["result"] == "OK", str(r))

    # korupsi simulasi profil lalu restore
    (d1 / "profile" / "Default" / "Cookies").write_text("KORUP")
    rc, r = run(root, "record-state", "instagram-dummy_satu", "logged_out", "--detail", "dummy qr")
    rc, r = run(root, "check-and-repair", "instagram-dummy_satu")
    check("restore dari snapshot", r["result"] == "OK", str(r))
    check("isi profil pulih", (d1 / "profile" / "Default" / "Cookies").read_text() == "dummy-cookie-session")
    # percobaan kedua untuk insiden sama ditolak
    rc, r = run(root, "restore", "instagram-dummy_satu")
    check("restore kedua insiden sama ditolak", r["result"] == "REFUSED", str(r))

    # backup rusak ditolak
    backups = sorted((d1 / "backups").glob("logged-in-*"))
    victim = backups[-1] / "Default" / "Cookies"
    victim.write_text("RUSAK")
    run(root, "record-state", "instagram-dummy_satu", "logged_in")
    run(root, "record-state", "instagram-dummy_satu", "logged_out")
    rc, r = run(root, "restore", "instagram-dummy_satu")
    check("backup utama rusak -> pulih dari salinan kedua (anti-hilang v2)",
          r.get("result") == "OK" and r.get("source") == "second_copy", str(r))
    rc, r = run(root, "verify", "instagram-dummy_satu")
    check("verify menandai backup tak terverifikasi", r["backup_verified"] is False, str(r))

    # challenge = stop total
    run(root, "record-state", "tiktok-dummy_dua", "challenge", "--detail", "dummy captcha")
    rc, r = run(root, "check-and-repair", "tiktok-dummy_dua")
    check("challenge stop total", r["result"] == "STOP_TOTAL", str(r))

    # scope silang: proses dummy berargumen user-data-dir profil 1
    prof1 = str((d1 / "profile").resolve())
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)",
                             f"--user-data-dir={prof1}"])
    try:
        time.sleep(0.3)
        rc, s1 = run(root, "status", "instagram-dummy_satu")
        rc, s2 = run(root, "status", "tiktok-dummy_dua")
        check("scope: proses terlihat di profilnya", proc.pid in s1["processes"], str(s1))
        check("scope: proses TIDAK terlihat di profil lain", proc.pid not in s2["processes"], str(s2))
        check("proses dummy tetap hidup", proc.poll() is None)
    finally:
        proc.terminate(); proc.wait(timeout=5)

    # kunci paralel: tahan flock, CLI harus SKIP_PARALLEL
    lock_fh = open(d1 / ".guard.lock", "w")
    fcntl.flock(lock_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    try:
        rc, r = run(root, "check-and-repair", "instagram-dummy_satu")
        check("kunci paralel menolak cek kedua", rc == 3 and r["result"] == "SKIP_PARALLEL", f"{rc} {r}")
    finally:
        fcntl.flock(lock_fh, fcntl.LOCK_UN); lock_fh.close()

    # heartbeat
    rc, r = run(root, "heartbeat", "instagram-dummy_satu")
    rc, s1 = run(root, "status", "instagram-dummy_satu")
    check("heartbeat segar terbaca", s1["heartbeat_fresh"] is True, str(s1))

    # ---------- v2 anti-hilang ----------
    run(root, "record-state", "instagram-dummy_satu", "logged_in")
    rc, r = run(root, "backup", "instagram-dummy_satu", "--reason", "login")
    check("snapshot berlapis reason login + immutable + salinan kedua",
          r["result"] == "OK" and r.get("immutable") and r["second_copy"]["result"] == "OK", str(r))
    imm = r["immutable"]
    rc, r = run(root, "record-state", "instagram-dummy_satu", "logged_out",
                "--detail", "session expired tiba-tiba")
    check("logout tiba-tiba terdeteksi server_cut, immutable utuh",
          r.get("kick_class") == "server_cut" and r.get("immutable_snapshot_kept") == imm, str(r))
    rc, r = run(root, "backup", "instagram-dummy_satu")
    check("snapshot logout ditolak, tidak menimpa immutable", r["result"] == "REFUSED", str(r))
    rc, r = run(root, "delete-snapshot", "instagram-dummy_satu", imm)
    check("hapus snapshot tanpa konfirmasi ditolak", rc == 7 and r["result"] == "REFUSED", str(r))
    rc, r = run(root, "delete-snapshot", "instagram-dummy_satu", imm,
                "--confirm", "instagram-dummy_satu")
    check("hapus snapshot immutable tetap ditolak", rc == 7 and r["result"] == "REFUSED", str(r))
    rc, r = run(root, "delete-profile", "instagram-dummy_satu",
                "--confirm", "instagram-dummy_satu")
    check("hapus profil selalu ditolak penjaga", rc == 7 and r["result"] == "REFUSED", str(r))
    rc, r = run(root, "drill", "instagram-dummy_satu")
    check("drill restore + salinan kedua lolos", r["result"] == "OK" and r["second_copy_verified"], str(r))

    # pruning kuota: immutable tidak terhapus
    run(root, "record-state", "instagram-dummy_satu", "logged_in")
    time.sleep(1.1)
    run(root, "backup", "instagram-dummy_satu", "--reason", "periodic")
    rc, r = run(root, "backup", "instagram-dummy_satu", "--reason", "periodic",
                extra_env={"SOCIAL_GUARD_QUOTA_BYTES": "1"})
    check("pruning kuota jalan, immutable terakhir tetap ada",
          r["result"] == "OK" and (d1 / "backups" / r["immutable"]).is_dir(), str(r))

    # ---------- v2 anti-tendang + checkpoint ----------
    rc, r = run(root, "task-begin", "instagram-dummy_satu", "tugas1")
    check("task-begin ok + timeout bertingkat", r["result"] == "OK" and r["timeouts_sec"]["page_load"] > 0, str(r))
    rc, r = run(root, "task-begin", "instagram-dummy_satu", "tugas2")
    check("proses/tugas kedua ditolak sebelum buka platform",
          rc == 6 and r["result"] == "REJECTED_SECOND_PROCESS", str(r))
    run(root, "task-checkpoint", "instagram-dummy_satu", "tugas1", "klik-follow", "--unverified")
    rc, r = run(root, "task-resume", "instagram-dummy_satu", "tugas1")
    check("checkpoint resume + aksi tak-terverifikasi tidak diulang",
          r["result"] == "RESUME" and "JANGAN ulangi" in r["next"], str(r))
    rc, r = run(root, "task-end", "instagram-dummy_satu", "tugas1", "success")
    check("task-end sukses + snapshot post-success", r["result"] == "OK" and r["clean_close"], str(r))

    # ---------- v2 circuit breaker ----------
    for i in range(3):
        run(root, "task-begin", "tiktok-dummy_dua", f"gagal{i}")
        run(root, "task-end", "tiktok-dummy_dua", f"gagal{i}", "failure")
    rc, r = run(root, "task-begin", "tiktok-dummy_dua", "gagal3")
    check("circuit breaker terbuka sesudah gagal beruntun",
          rc == 5 and r["result"] == "BLOCKED_BREAKER", str(r))
    st_path = root / "tiktok-dummy_dua" / "state.json"
    st = json.loads(st_path.read_text()); st["breaker"]["cooldown_until"] = time.time() - 1
    st_path.write_text(json.dumps(st))
    rc, r = run(root, "task-begin", "tiktok-dummy_dua", "percobaan-half-open")
    check("breaker half-open satu percobaan", r["result"] == "OK" and r["breaker"] == "half_open", str(r))
    rc, r = run(root, "task-end", "tiktok-dummy_dua", "percobaan-half-open", "success")
    check("breaker tertutup sesudah half-open sukses", r["breaker"] == "closed", str(r))

    # ---------- v2 antre prioritas + skip tercatat ----------
    run(root, "queue-add", "instagram-dummy_satu", "rendah", "--priority", "9")
    run(root, "queue-add", "instagram-dummy_satu", "tinggi", "--priority", "1")
    run(root, "queue-add", "instagram-dummy_satu", "kedaluwarsa", "--priority", "2", "--max-wait", "0.01")
    time.sleep(0.05)
    rc, r = run(root, "queue-next", "instagram-dummy_satu")
    check("antre prioritas: tertinggi dulu, kedaluwarsa skip tercatat",
          r["next"]["task"] == "tinggi" and len(r["skipped"]) == 1, str(r))

    # ---------- v2 gerbang beban + timeouts + self-test ----------
    rc, r = run(root, "load-gate", extra_env={"SOCIAL_GUARD_FAKE_LOAD": "99"})
    check("gerbang beban menunda saat load tinggi", r["ok"] is False, str(r))
    rc, r = run(root, "task-begin", "instagram-dummy_satu", "beban",
                extra_env={"SOCIAL_GUARD_FAKE_LOAD": "99"})
    check("task ditunda gerbang beban, bukan dipaksa", rc == 4 and r["result"] == "DEFERRED_LOAD", str(r))
    rc, r = run(root, "timeouts", "instagram-dummy_satu")
    check("timeout bertingkat + retry backoff+jitter",
          r["timeouts_sec"]["task_deadline"] > 0 and len(r["retry_delays_sec"]) == 2, str(r))
    rc, r = run(root, "self-test")
    check("self-test v2 semua platform lengkap", r["result"] == "OK", str(r))

    # ---------- v2 watchdog macet: hanya profil sendiri ----------
    prof2 = str((root / "tiktok-dummy_dua" / "profile").resolve())
    proc_stuck = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)",
                                   f"--user-data-dir={prof1}"])
    proc_other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)",
                                   f"--user-data-dir={prof2}"])
    try:
        time.sleep(0.3)
        hb = {"ts": "2020-01-01T00:00:00+00:00", "task": "macet", "step": "muat-halaman"}
        (d1 / "runs" / "heartbeat.json").write_text(json.dumps(hb))
        rc, r = run(root, "watchdog", "instagram-dummy_satu", "--slow-sec", "1", "--stuck-sec", "2")
        time.sleep(0.3)
        check("watchdog deteksi macet dari heartbeat basi", r["verdict"] == "stuck", str(r))
        check("proses macet profil sendiri dipulihkan/ditutup", proc_stuck.poll() is not None)
        check("proses profil lain tidak disentuh watchdog", proc_other.poll() is None)
    finally:
        for pr in (proc_stuck, proc_other):
            if pr.poll() is None:
                pr.terminate(); pr.wait(timeout=5)

    # ---------- v2 anti-hilang total: profil + snapshot utama hilang ----------
    import shutil as _sh
    run(root, "record-state", "instagram-dummy_satu", "logged_in")
    run(root, "backup", "instagram-dummy_satu", "--reason", "pre-risk")
    run(root, "record-state", "instagram-dummy_satu", "logged_out", "--detail", "profil hilang simulasi")
    _sh.rmtree(d1 / "profile")
    for bdir in (d1 / "backups").glob("logged-in-*"):
        _sh.rmtree(bdir)
    rc, r = run(root, "check-and-repair", "instagram-dummy_satu")
    check("profil hilang terdeteksi + pulih dari salinan kedua",
          r.get("result") == "OK" and r.get("source") == "second_copy" and r.get("lost_after") is None, str(r))
    check("isi profil pulih dari salinan kedua",
          (d1 / "profile" / "Default" / "Cookies").read_text() == "dummy-cookie-session")

    # registry + metrik
    rc, r = run(root, "sync-registry")
    check("registri anti-hilang memuat semua akun", len(r["accounts"]) == 2, str(r))
    rc, r = run(root, "metrics", "instagram-dummy_satu")
    check("metrik kesehatan tercatat", r["metrics"].get("snapshot", 0) >= 1 and r["metrics"].get("stuck", 0) >= 1, str(r))


print(f"\n{passed} lolos, {failed} gagal")
sys.exit(1 if failed else 0)
