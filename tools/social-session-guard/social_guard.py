#!/usr/bin/env python3
"""Penjaga sesi media sosial generik per akun (VM) v2.

v2: anti-macet (watchdog heartbeat, gerbang beban, circuit breaker),
anti-timeout (timeout bertingkat, checkpoint/resume, antre prioritas),
anti-hilang (snapshot berlapis immutable + salinan kedua lokal + drill),
anti-tendang (satu proses per profil, deteksi tendangan, anti ping-pong).

Satu akun = satu folder profil Chromium sendiri + satu penjaga + satu antre.
Snapshot hanya saat login terverifikasi, manifest sha256, 7 generasi,
test-restore di salinan, restore menolak backup tak terverifikasi,
maks satu percobaan pulih lalu berhenti+lapor, scope proses mutlak per
folder profil, kunci anti-paralel, heartbeat, log terstruktur.

Alat ini TIDAK login sendiri, tidak menyimpan OTP/password/token,
dan tidak menyentuh profil akun lain.
"""
import argparse, fcntl, hashlib, json, os, random, re, shutil, signal, sys, time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = Path.home() / "workspace" / "social-profiles"
GENERATIONS = 7
FRESH_LOGIN_HOURS = 24
ORPHAN_MIN_AGE_SEC = 180
EXCLUDE_DIRS = {"Cache", "Code Cache", "GPUCache", "ShaderCache", "GrShaderCache",
                "Crashpad", "blob_storage", "Service Worker/CacheStorage"}
STATES = {"logged_in", "logged_out", "challenge", "limit", "blocked", "unknown"}


def root():
    return Path(os.environ.get("SOCIAL_GUARD_ROOT", str(DEFAULT_ROOT)))


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def load_platforms():
    return json.loads((HERE / "platforms.json").read_text())["platforms"]


def slug_ok(s):
    return bool(re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", s))


def acct_dir(name):
    if not slug_ok(name):
        raise SystemExit(f"nama akun tidak valid: {name}")
    return root() / name


def read_json(p, default=None):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return default


def write_json(p, data):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    tmp.replace(p)


def log_event(d, event, **kw):
    rec = {"ts": now_iso(), "event": event, **kw}
    f = Path(d) / "runs" / "guard-log.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    rotate_log(f)
    with open(f, "a") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


class GuardLock:
    """Kunci anti-paralel per akun (flock nonblocking)."""
    def __init__(self, d):
        self.path = Path(d) / ".guard.lock"; self.fh = None
    def acquire(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fh = open(self.path, "w")
        try:
            fcntl.flock(self.fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except BlockingIOError:
            self.fh.close(); self.fh = None
            return False
    def release(self):
        if self.fh:
            fcntl.flock(self.fh, fcntl.LOCK_UN); self.fh.close(); self.fh = None


def profile_dir(d):
    return Path(d) / "profile"


def proc_cmdline(pid):
    try:
        raw = Path(f"/proc/{pid}/cmdline").read_bytes()
        return [a.decode(errors="replace") for a in raw.split(b"\0") if a]
    except Exception:
        return []


def proc_age_sec(pid):
    try:
        stat = Path(f"/proc/{pid}/stat").read_text().rsplit(") ", 1)[1].split()
        start_ticks = int(stat[19])
        uptime = float(Path("/proc/uptime").read_text().split()[0])
        hz = os.sysconf("SC_CLK_TCK")
        return uptime - start_ticks / hz
    except Exception:
        return None


def scoped_processes(d):
    """Hanya proses yang --user-data-dir-nya PERSIS folder profil akun ini."""
    target = str(profile_dir(d).resolve())
    out = []
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():
            continue
        pid = int(p.name)
        if pid == os.getpid():
            continue
        for arg in proc_cmdline(pid):
            if arg == f"--user-data-dir={target}":
                out.append(pid); break
    return out


def kill_scoped(d, pid):
    """Bunuh hanya bila terverifikasi ulang milik profil ini. Selain itu tolak."""
    if pid not in scoped_processes(d):
        return False
    try:
        os.kill(pid, signal.SIGTERM)
        return True
    except ProcessLookupError:
        return True


def heartbeat_fresh(d, max_age=120):
    hb = read_json(Path(d) / "runs" / "heartbeat.json")
    if not hb or not hb.get("ts"):
        return False
    try:
        ts = datetime.fromisoformat(hb["ts"]).timestamp()
        return time.time() - ts <= max_age
    except Exception:
        return False


def iter_profile_files(base):
    base = Path(base)
    for p in sorted(base.rglob("*")):
        if p.is_dir():
            continue
        rel = p.relative_to(base).as_posix()
        if any(rel == e or rel.startswith(e + "/") for e in EXCLUDE_DIRS):
            continue
        if p.name in ("SingletonLock", "SingletonCookie", "SingletonSocket"):
            continue
        yield p, rel


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest(base):
    files = {}
    for p, rel in iter_profile_files(base):
        files[rel] = {"sha256": sha256_file(p), "size": p.stat().st_size}
    return {"created": now_iso(), "files": files}


def verify_manifest(base, manifest):
    if not manifest or "files" not in manifest:
        return False, "manifest tidak ada/rusak"
    for rel, meta in manifest["files"].items():
        p = Path(base) / rel
        if not p.is_file():
            return False, f"berkas hilang: {rel}"
        if sha256_file(p) != meta["sha256"]:
            return False, f"checksum beda: {rel}"
    return True, f"{len(manifest['files'])} berkas cocok"


def backups(d):
    b = Path(d) / "backups"
    if not b.is_dir():
        return []
    return sorted([x for x in b.iterdir() if x.is_dir() and x.name.startswith("logged-in-")])


def latest_backup(d):
    bs = backups(d)
    return bs[-1] if bs else None


# ---------------- v2: metrik, beban, breaker, anti-hilang ----------------
LOG_MAX_BYTES = 1_000_000
DEFAULT_QUOTA_BYTES = 2 * 1024**3

def rotate_log(f):
    try:
        if f.is_file() and f.stat().st_size > LOG_MAX_BYTES:
            for i in (2, 1):
                src = f.with_suffix(f".jsonl.{i}")
                if src.exists():
                    src.replace(f.with_suffix(f".jsonl.{i+1}"))
            f.replace(f.with_suffix(".jsonl.1"))
    except Exception:
        pass

def backup_root():
    return Path(os.environ.get("SOCIAL_GUARD_BACKUP_ROOT",
                str(Path.home() / "workspace" / "social-profiles-backup")))

def metrics_path(d):
    return Path(d) / "runs" / "metrics.json"

def bump_metric(d, key, n=1):
    m = read_json(metrics_path(d), {}) or {}
    m[key] = m.get(key, 0) + n
    m["updated"] = now_iso()
    write_json(metrics_path(d), m)
    return m

def adapter_of(d):
    cfg = read_json(Path(d) / "config.json", {}) or {}
    return cfg.get("adapter") or {}

def load_gate():
    """Gerbang beban global: tunda tugas baru bila mesin kepenuhan."""
    fake_load = os.environ.get("SOCIAL_GUARD_FAKE_LOAD")
    fake_mem = os.environ.get("SOCIAL_GUARD_FAKE_MEM_MB")
    load1 = float(fake_load) if fake_load else os.getloadavg()[0]
    if fake_mem:
        mem_mb = float(fake_mem)
    else:
        mem_mb = None
        try:
            for line in Path("/proc/meminfo").read_text().splitlines():
                if line.startswith("MemAvailable:"):
                    mem_mb = int(line.split()[1]) / 1024
        except Exception:
            pass
    max_load = float(os.environ.get("SOCIAL_GUARD_MAX_LOAD", "7"))
    min_mem = float(os.environ.get("SOCIAL_GUARD_MIN_MEM_MB", "400"))
    ok = load1 <= max_load and (mem_mb is None or mem_mb >= min_mem)
    return {"ok": ok, "load1": round(load1, 2), "max_load": max_load,
            "mem_available_mb": round(mem_mb) if mem_mb else None, "min_mem_mb": min_mem,
            "action": "jalan" if ok else "tunda tugas baru, catat, jangan dipaksa"}

def proc_info(pid):
    info = {"pid": pid, "state": None, "ppid": None, "rss_mb": None, "age_sec": proc_age_sec(pid)}
    try:
        stat = Path(f"/proc/{pid}/stat").read_text().rsplit(") ", 1)[1].split()
        info["state"] = stat[0]; info["ppid"] = int(stat[1])
        info["zombie"] = stat[0] == "Z"
        info["orphan"] = int(stat[1]) == 1
    except Exception:
        info["zombie"] = False; info["orphan"] = False
    try:
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                info["rss_mb"] = round(int(line.split()[1]) / 1024, 1)
    except Exception:
        pass
    return info

def breaker_of(d):
    st = read_json(Path(d) / "state.json", {}) or {}
    return st.get("breaker") or {"status": "closed", "failures": 0}

def breaker_gate(d):
    """closed=jalan, open=tunggu cooldown, half_open=satu percobaan."""
    b = breaker_of(d)
    if b.get("status") == "open":
        remain = b.get("cooldown_until", 0) - time.time()
        if remain > 0:
            return {"ok": False, "breaker": "open", "retry_in_sec": round(remain),
                    "reason": b.get("reason", "gagal beruntun")}
        st = read_json(Path(d) / "state.json", {}) or {}
        b["status"] = "half_open"; b["half_open_trials_left"] = 1
        st["breaker"] = b; write_json(Path(d) / "state.json", st)
        log_event(d, "breaker_half_open")
        return {"ok": True, "breaker": "half_open", "trials_left": 1}
    if b.get("status") == "half_open" and b.get("half_open_trials_left", 0) <= 0:
        return {"ok": False, "breaker": "half_open_exhausted", "reason": "percobaan half-open sudah dipakai"}
    return {"ok": True, "breaker": b.get("status", "closed")}

def breaker_record(d, outcome, reason=""):
    """outcome: success|failure|challenge. Challenge membuka breaker panjang."""
    cfg = adapter_of(d).get("circuit_breaker") or {}
    threshold = cfg.get("fail_threshold", 3)
    st = read_json(Path(d) / "state.json", {}) or {}
    b = st.get("breaker") or {"status": "closed", "failures": 0}
    if outcome == "success":
        b = {"status": "closed", "failures": 0, "last_success": now_iso()}
        bump_metric(d, "success")
    elif outcome == "challenge":
        cd = cfg.get("challenge_cooldown_sec", 86400)
        b = {"status": "open", "failures": b.get("failures", 0) + 1,
             "cooldown_until": time.time() + cd, "reason": reason or "challenge/limit: STOP TOTAL"}
        bump_metric(d, "challenge_stop")
    else:
        b["failures"] = b.get("failures", 0) + 1
        bump_metric(d, "failure")
        if b.get("status") == "half_open" or b["failures"] >= threshold:
            cd = cfg.get("cooldown_sec", 900) * min(b["failures"], 4)
            b.update({"status": "open", "cooldown_until": time.time() + cd,
                      "reason": reason or "gagal beruntun"})
    if b.get("status") == "half_open" and outcome != "success":
        b["half_open_trials_left"] = 0
    st["breaker"] = b; write_json(Path(d) / "state.json", st)
    log_event(d, "breaker_record", outcome=outcome, breaker=b.get("status"), failures=b.get("failures"))
    return b

def classify_kick(state, detail=""):
    """Bedakan tendangan: sibuk vs korup lokal vs diputus server vs challenge."""
    t = (detail or "").lower()
    if state in ("challenge", "limit") or any(k in t for k in ("captcha", "checkpoint", "verify", "suspicious")):
        return "challenge_platform"
    if any(k in t for k in ("session expired", "terminated", "playing somewhere else", "new location", "new device", "suspended", "banned", "disabled")):
        return "server_cut"
    if any(k in t for k in ("blank", "cookie", "indexeddb", "korup", "corrupt", "profil kosong", "hilang")):
        return "corrupt_local"
    if state == "logged_out":
        return "server_cut"
    if state == "blocked":
        return "blocked_network"
    return "unknown"

def immutable_backup_name(d):
    rec = read_json(Path(d) / "backups" / "IMMUTABLE.json", {}) or {}
    return rec.get("backup")

def dir_size(base):
    total = 0
    for p in Path(base).rglob("*"):
        if p.is_file():
            total += p.stat().st_size
    return total

def prune_quota(d, quota=None):
    """Pruning kuota aman: snapshot immutable/terverifikasi terakhir tak pernah dihapus."""
    quota = quota or int(os.environ.get("SOCIAL_GUARD_QUOTA_BYTES", DEFAULT_QUOTA_BYTES))
    keep = immutable_backup_name(d)
    bs = backups(d)
    latest = bs[-1].name if bs else None
    removed = []
    while sum(dir_size(b) for b in backups(d)) > quota:
        candidates = [b for b in backups(d) if b.name not in (keep, latest)]
        if not candidates:
            break
        shutil.rmtree(candidates[0], ignore_errors=True)
        removed.append(candidates[0].name)
    if removed:
        log_event(d, "prune_quota", removed=removed, quota=quota, kept_immutable=keep)
    return {"removed": removed, "kept_immutable": keep, "quota_bytes": quota,
            "size_bytes": sum(dir_size(b) for b in backups(d))}

def sync_second_copy(d, backup_dir):
    """Salinan kedua lokal terpisah, checksum terverifikasi. Tidak diunggah."""
    dest_root = backup_root() / Path(d).name
    dest = dest_root / "latest-verified"
    tmp = dest_root / "latest-verified.tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(backup_dir, tmp)
    manifest = read_json(tmp / "manifest.json")
    ok, msg = verify_manifest(tmp, manifest)
    if not ok:
        shutil.rmtree(tmp, ignore_errors=True)
        return {"result": "FAILED", "reason": f"salinan kedua tak terverifikasi: {msg}"}
    shutil.rmtree(dest, ignore_errors=True)
    tmp.replace(dest)
    write_json(dest_root / "SECOND-COPY.json",
               {"account": Path(d).name, "source_backup": Path(backup_dir).name,
                "synced": now_iso(), "detail": msg, "uploaded": False})
    log_event(d, "second_copy", backup=Path(backup_dir).name, detail=msg)
    return {"result": "OK", "path": str(dest), "detail": msg}

def second_copy_dir(d):
    dest = backup_root() / Path(d).name / "latest-verified"
    return dest if dest.is_dir() else None

def profile_lost_reason(d):
    prof = profile_dir(d)
    if not prof.is_dir():
        return "folder profil hilang"
    files = list(iter_profile_files(prof))
    if not files:
        return "profil kosong"
    names = " ".join(rel.lower() for _, rel in files)
    if "cookie" not in names and "local state" not in names and "indexeddb" not in names:
        return "cookie/IndexedDB tidak ditemukan"
    return None


def do_backup(d, verified_login=False, reason="periodic"):
    state = read_json(Path(d) / "state.json", {}) or {}
    fresh = False
    if state.get("state") == "logged_in" and state.get("ts"):
        try:
            age_h = (time.time() - datetime.fromisoformat(state["ts"]).timestamp()) / 3600
            fresh = age_h <= FRESH_LOGIN_HOURS
        except Exception:
            pass
    if not (verified_login or fresh):
        return {"result": "REFUSED", "reason": "login belum terverifikasi segar; snapshot hanya saat terbukti login"}
    if scoped_processes(d):
        return {"result": "REFUSED", "reason": "profil sedang dipakai proses; backup ditunda"}
    prof = profile_dir(d)
    if not prof.is_dir() or not any(iter_profile_files(prof)):
        return {"result": "REFUSED", "reason": "profil kosong; tidak membuat snapshot kosong"}
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = Path(d) / "backups" / f"logged-in-{stamp}"
    if dest.exists():
        dest = Path(d) / "backups" / f"logged-in-{stamp}-{int(time.time())}"
    dest.mkdir(parents=True)
    for p, rel in iter_profile_files(prof):
        tgt = dest / rel; tgt.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, tgt)
    manifest = build_manifest(dest)
    write_json(dest / "manifest.json", manifest)
    ok, msg = verify_manifest(dest, manifest)
    if not ok:
        shutil.rmtree(dest, ignore_errors=True)
        return {"result": "FAILED", "reason": f"verifikasi snapshot gagal: {msg}"}
    # Anti-hilang: snapshot bagus terakhir ditandai immutable, salinan kedua lokal.
    write_json(Path(d) / "backups" / "IMMUTABLE.json",
               {"backup": dest.name, "reason": reason, "ts": now_iso(),
                "rule": "tidak boleh tertimpa logout/QR/challenge, tidak boleh ter-pruning"})
    second = sync_second_copy(d, dest)
    for old in backups(d)[:-GENERATIONS]:
        if old.name != dest.name:
            shutil.rmtree(old, ignore_errors=True)
    prune = prune_quota(d)
    bump_metric(d, "snapshot")
    log_event(d, "backup", backup=dest.name, files=len(manifest["files"]), reason=reason)
    return {"result": "OK", "backup": dest.name, "files": len(manifest["files"]),
            "reason": reason, "immutable": dest.name, "second_copy": second, "prune": prune}


def do_test_restore(d):
    b = latest_backup(d)
    if not b:
        return {"result": "NO_BACKUP"}
    manifest = read_json(b / "manifest.json")
    ok, msg = verify_manifest(b, manifest)
    if not ok:
        return {"result": "REFUSED", "reason": f"backup tak terverifikasi: {msg}"}
    tmp = Path(d) / "runs" / "test-restore-copy"
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(b, tmp, ignore=shutil.ignore_patterns("manifest.json"))
    ok, msg = verify_manifest(tmp, manifest)
    shutil.rmtree(tmp, ignore_errors=True)
    log_event(d, "test_restore", backup=b.name, ok=ok, detail=msg)
    return {"result": "OK" if ok else "FAILED", "backup": b.name, "detail": msg}


def do_restore(d):
    """Maks satu percobaan pulih per insiden; sesudah itu berhenti+lapor."""
    state = read_json(Path(d) / "state.json", {}) or {}
    if state.get("restore_attempted_for") == state.get("incident_id") and state.get("incident_id"):
        return {"result": "REFUSED", "reason": "satu percobaan pulih sudah dipakai untuk insiden ini; berhenti dan lapor user"}
    b = latest_backup(d)
    source = "primary"
    manifest = read_json(b / "manifest.json") if b else None
    ok, msg = verify_manifest(b, manifest) if b else (False, "tidak ada snapshot utama")
    if not ok:
        # Anti-hilang: jatuh ke salinan kedua lokal bila utama hilang/rusak.
        sc = second_copy_dir(d)
        if sc:
            sc_manifest = read_json(sc / "manifest.json")
            sc_ok, sc_msg = verify_manifest(sc, sc_manifest)
            if sc_ok:
                b, manifest, ok, msg, source = sc, sc_manifest, True, sc_msg, "second_copy"
    if not b:
        return {"result": "NO_BACKUP", "reason": "tidak ada snapshot; user harus login sendiri"}
    if not ok:
        log_event(d, "restore_refused_unverified", backup=b.name, detail=msg)
        return {"result": "REFUSED", "reason": f"backup tak terverifikasi, restore ditolak: {msg}"}
    if scoped_processes(d):
        return {"result": "REFUSED", "reason": "profil sedang dipakai; restore ditunda"}
    prof = profile_dir(d)
    pre = Path(d) / "backups" / f"pre-restore-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{int(time.time()*1000)%100000}"
    if prof.is_dir() and any(prof.iterdir()):
        shutil.copytree(prof, pre)
    shutil.rmtree(prof, ignore_errors=True)
    prof.mkdir(parents=True)
    for p, rel in iter_profile_files(b):
        if rel == "manifest.json":
            continue
        tgt = prof / rel; tgt.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, tgt)
    state["restore_attempted_for"] = state.get("incident_id")
    state["last_restore"] = {"ts": now_iso(), "backup": b.name}
    write_json(Path(d) / "state.json", state)
    bump_metric(d, "restore")
    log_event(d, "restore", backup=b.name, source=source)
    return {"result": "OK", "backup": b.name, "source": source,
            "next": "verifikasi login read-only sekali; bila tetap logout/challenge, berhenti dan lapor user"}


def cmd_init(args):
    platforms = load_platforms()
    if args.platform not in platforms:
        raise SystemExit(f"platform tidak dikenal: {args.platform}; pilihan: {', '.join(sorted(platforms))}")
    user = args.username.lstrip("@").lower()
    if not slug_ok(user):
        raise SystemExit("username tidak valid untuk nama folder")
    name = f"{args.platform}-{user}"
    d = acct_dir(name)
    if d.exists() and (d / "config.json").exists():
        print(json.dumps({"result": "EXISTS", "account": name, "dir": str(d)})); return
    for sub in ("profile", "backups", "runs"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    adapter = platforms[args.platform]
    cfg = {"account": name, "platform": args.platform, "username": user,
           "home": args.home or adapter["recommended_home"],
           "adapter": adapter, "created": now_iso(), "mode": "planned-empty",
           "note": "Belum login. Login dilakukan user lewat jalur aman; alat tidak login sendiri."}
    write_json(d / "config.json", cfg)
    write_json(d / "state.json", {"state": "unknown", "ts": None, "incident_id": None})
    log_event(d, "init", platform=args.platform, username=user)
    print(json.dumps({"result": "OK", "account": name, "dir": str(d),
                      "profile": str(profile_dir(d)), "home": cfg["home"],
                      "next": "user login sekali di profil ini, verifikasi username, record-state logged_in, lalu backup"}, ensure_ascii=False))


def cmd_list(args):
    r = root(); out = []
    if r.is_dir():
        for d in sorted(r.iterdir()):
            cfg = read_json(d / "config.json")
            if cfg:
                st = read_json(d / "state.json", {}) or {}
                out.append({"account": d.name, "platform": cfg.get("platform"),
                            "home": cfg.get("home"), "mode": cfg.get("mode"),
                            "state": st.get("state"), "backups": len(backups(d))})
    print(json.dumps(out, indent=2, ensure_ascii=False))


def status_of(d):
    cfg = read_json(Path(d) / "config.json", {}) or {}
    st = read_json(Path(d) / "state.json", {}) or {}
    b = latest_backup(d)
    return {"account": Path(d).name, "platform": cfg.get("platform"), "home": cfg.get("home"),
            "mode": cfg.get("mode"), "state": st.get("state"), "state_ts": st.get("ts"),
            "processes": scoped_processes(d), "heartbeat_fresh": heartbeat_fresh(d),
            "latest_backup": b.name if b else None, "backup_generations": len(backups(d)),
            "immutable_snapshot": immutable_backup_name(d),
            "second_copy": bool(second_copy_dir(d)),
            "breaker": breaker_of(d).get("status", "closed"),
            "profile_lost": profile_lost_reason(d),
            "processes_info": [proc_info(pid) for pid in scoped_processes(d)],
            "conflict_risk": len(scoped_processes(d)) > 1 and not heartbeat_fresh(d)}


def cmd_status(args):
    if args.account:
        print(json.dumps(status_of(acct_dir(args.account)), indent=2, ensure_ascii=False)); return
    r = root()
    rows = [status_of(d) for d in sorted(r.iterdir()) if (d / "config.json").exists()] if r.is_dir() else []
    print(json.dumps(rows, indent=2, ensure_ascii=False))


def cmd_record_state(args):
    if args.state not in STATES:
        raise SystemExit(f"state harus salah satu: {', '.join(sorted(STATES))}")
    d = acct_dir(args.account)
    st = read_json(d / "state.json", {}) or {}
    prev = st.get("state")
    incident = st.get("incident_id")
    if args.state in ("logged_out", "challenge", "limit") and prev != args.state:
        incident = f"incident-{int(time.time())}"
    if args.state == "logged_in":
        incident = None
    kick = classify_kick(args.state, args.detail)
    st.update({"state": args.state, "ts": now_iso(), "detail": args.detail,
               "incident_id": incident, "last_kick_class": kick})
    if args.state == "logged_in":
        st.pop("restore_attempted_for", None)
    write_json(d / "state.json", st)
    cfg = read_json(d / "config.json", {}) or {}
    if args.state == "logged_in" and cfg.get("mode") == "planned-empty":
        cfg["mode"] = "active"; write_json(d / "config.json", cfg)
    if args.state in ("challenge", "limit"):
        breaker_record(d, "challenge", f"{args.state}: {args.detail}")
    if args.state == "logged_out":
        bump_metric(d, "kick_" + kick)
    log_event(d, "record_state", state=args.state, prev=prev, detail=args.detail, kick_class=kick,
              immutable_kept=immutable_backup_name(d))
    stop = args.state in ("challenge", "limit")
    print(json.dumps({"result": "RECORDED", "account": args.account, "state": args.state,
                      "prev": prev, "stop_total": stop, "kick_class": kick,
                      "immutable_snapshot_kept": immutable_backup_name(d),
                      "next": "STOP TOTAL, lapor user, jangan retry" if stop else
                              ("backup snapshot sekarang" if args.state == "logged_in" else "check-and-repair maks satu percobaan pulih")},
                     ensure_ascii=False))


def cmd_heartbeat(args):
    d = acct_dir(args.account)
    write_json(d / "runs" / "heartbeat.json",
               {"ts": now_iso(), "pid": args.pid or os.getpid(),
                "task": args.task, "step": args.step})
    print(json.dumps({"result": "OK", "account": args.account, "step": args.step}))


def with_lock(d, fn):
    lock = GuardLock(d)
    if not lock.acquire():
        print(json.dumps({"result": "SKIP_PARALLEL", "reason": "penjaga akun ini sedang jalan"}))
        return 3
    try:
        print(json.dumps(fn(), ensure_ascii=False)); return 0
    finally:
        lock.release()


def cmd_check_and_repair(args):
    d = acct_dir(args.account)
    def work():
        st = read_json(d / "state.json", {}) or {}
        procs = scoped_processes(d)
        actions = []
        # Chromium yatim: tua, tanpa heartbeat pemilik, tetap yatim sesudah cek ulang.
        if procs and not heartbeat_fresh(d):
            orphans = [p for p in procs if (proc_age_sec(p) or 0) >= ORPHAN_MIN_AGE_SEC]
            if orphans:
                time.sleep(0.2)  # cek ulang singkat; di produksi jeda lebih panjang
                for pid in orphans:
                    if kill_scoped(d, pid):
                        actions.append(f"proses yatim profil sendiri dimatikan: {pid}")
        if st.get("state") in ("challenge", "limit"):
            log_event(d, "check_and_repair", result="STOP_TOTAL", state=st.get("state"))
            return {"result": "STOP_TOTAL", "state": st.get("state"), "actions": actions,
                    "next": "berhenti total, lapor user; challenge/limit tidak bisa dipulihkan alat"}
        lost = profile_lost_reason(d)
        if lost and st.get("state") in ("logged_in", "logged_out", "unknown"):
            if not st.get("incident_id"):
                st["incident_id"] = f"incident-lost-{int(time.time())}"
                write_json(d / "state.json", st)
            bump_metric(d, "lost_detected")
            before = lost
            res = do_restore(d)
            after = profile_lost_reason(d)
            log_event(d, "lost_incident", before=before, after=after, result=res["result"])
            return {**res, "lost_before": before, "lost_after": after, "actions": actions,
                    "next": "verifikasi login read-only sekali; bila tetap gagal berhenti dan lapor user"}
        if st.get("state") == "logged_out":
            res = do_restore(d)
            log_event(d, "check_and_repair", result=res["result"], actions=actions)
            return {**res, "actions": actions}
        if st.get("state") == "logged_in" and not scoped_processes(d):
            res = do_backup(d)
            return {"result": "HEALTHY", "backup": res, "actions": actions}
        return {"result": "NO_ACTION", "state": st.get("state"), "actions": actions,
                "next": "cek read-only dulu, record-state, baru repair"}
    return with_lock(d, work)


def cmd_verify(args):
    d = acct_dir(args.account)
    cfg = read_json(d / "config.json")
    checks = {"config_valid": bool(cfg), "profile_exists": profile_dir(d).is_dir(),
              "scoped_processes": scoped_processes(d), "heartbeat_fresh": heartbeat_fresh(d)}
    b = latest_backup(d)
    if b:
        ok, msg = verify_manifest(b, read_json(b / "manifest.json"))
        checks["latest_backup"] = b.name; checks["backup_verified"] = ok; checks["backup_detail"] = msg
    else:
        checks["latest_backup"] = None; checks["backup_verified"] = None
    print(json.dumps({"account": args.account, **checks}, indent=2, ensure_ascii=False))


# ---------------- v2: watchdog, tugas, antre, registry, drill ----------------
def active_task(d):
    return read_json(Path(d) / "runs" / "active-task.json")

def cmd_watchdog(args):
    """Bedakan lambat vs macet dari umur heartbeat; tangga pemulihan scope sendiri."""
    d = acct_dir(args.account)
    wd = adapter_of(d).get("watchdog") or {}
    slow = args.slow_sec or wd.get("slow_sec", 90)
    stuck = args.stuck_sec or wd.get("stuck_sec", 240)
    hb = read_json(d / "runs" / "heartbeat.json") or {}
    age = None
    if hb.get("ts"):
        try:
            age = time.time() - datetime.fromisoformat(hb["ts"]).timestamp()
        except Exception:
            pass
    procs = scoped_processes(d)
    if age is None:
        verdict = "no_heartbeat"
    elif age <= slow:
        verdict = "healthy"
    elif age <= stuck:
        verdict = "slow"
    else:
        verdict = "stuck"
    actions = []
    if verdict == "stuck":
        bump_metric(d, "stuck")
        # Tangga: sinyal lunak -> tutup bersih profil sendiri. Tidak sentuh profil lain.
        for pid in procs:
            if kill_scoped(d, pid):
                actions.append(f"sinyal lunak+tutup bersih proses profil sendiri: {pid}")
        if procs:
            time.sleep(0.3)
            actions.append("buka ulang diminta ke tugas berikutnya (reopen_requested)")
            write_json(d / "runs" / "reopen-requested.json", {"ts": now_iso(), "reason": "watchdog stuck"})
        lost = profile_lost_reason(d)
        if lost:
            res = do_restore(d)
            actions.append(f"profil korup/hilang ({lost}): restore {res['result']}")
        bump_metric(d, "recovered" if actions else "stuck_unrecovered")
    log_event(d, "watchdog", verdict=verdict, heartbeat_age_sec=round(age) if age else None,
              step=hb.get("step"), actions=actions)
    print(json.dumps({"account": args.account, "verdict": verdict,
                      "heartbeat_age_sec": round(age) if age is not None else None,
                      "last_step": hb.get("step"), "slow_sec": slow, "stuck_sec": stuck,
                      "processes": [proc_info(pid) for pid in procs], "actions": actions,
                      "next": "tunggu" if verdict in ("healthy", "slow") else
                              "berhenti dan lapor user bila berulang" if verdict == "stuck" else "cek read-only"},
                     ensure_ascii=False))

def cmd_task_begin(args):
    """Anti-tendang + anti-macet: gerbang beban, breaker, satu tugas/proses per profil."""
    d = acct_dir(args.account)
    gate = load_gate()
    if not gate["ok"]:
        bump_metric(d, "load_deferred")
        log_event(d, "task_deferred_load", task=args.task, gate=gate)
        print(json.dumps({"result": "DEFERRED_LOAD", "gate": gate})); return 4
    bg = breaker_gate(d)
    if not bg["ok"]:
        log_event(d, "task_blocked_breaker", task=args.task, breaker=bg)
        print(json.dumps({"result": "BLOCKED_BREAKER", **bg})); return 5
    at = active_task(d)
    if at and heartbeat_fresh(d, max_age=args.stuck_sec or 240):
        # Proses/tugas kedua ditolak SEBELUM membuka platform.
        bump_metric(d, "second_process_rejected")
        log_event(d, "second_task_rejected", task=args.task, active=at.get("task"))
        print(json.dumps({"result": "REJECTED_SECOND_PROCESS",
                          "reason": "profil ini sudah dipakai tugas aktif; proses kedua ditolak sebelum membuka platform",
                          "active_task": at.get("task")})); return 6
    if scoped_processes(d) and heartbeat_fresh(d):
        print(json.dumps({"result": "REJECTED_SECOND_PROCESS",
                          "reason": "browser profil ini sudah jalan dengan heartbeat segar"})); return 6
    cfg = adapter_of(d)
    write_json(d / "runs" / "active-task.json",
               {"task": args.task, "started": now_iso(), "priority": args.priority,
                "deadline_sec": (cfg.get("timeouts_sec") or {}).get("task_deadline"),
                "timeouts_sec": cfg.get("timeouts_sec"), "retry": cfg.get("retry")})
    write_json(d / "runs" / "heartbeat.json", {"ts": now_iso(), "task": args.task, "step": "begin"})
    # Half-open: satu percobaan ini menghabiskan jatahnya.
    st = read_json(d / "state.json", {}) or {}
    b = st.get("breaker") or {}
    if b.get("status") == "half_open":
        b["half_open_trials_left"] = 0; st["breaker"] = b; write_json(d / "state.json", st)
    log_event(d, "task_begin", task=args.task, priority=args.priority)
    print(json.dumps({"result": "OK", "account": args.account, "task": args.task,
                      "timeouts_sec": cfg.get("timeouts_sec"), "retry": cfg.get("retry"),
                      "breaker": bg.get("breaker"), "load_gate": gate}, ensure_ascii=False))

def cmd_task_checkpoint(args):
    d = acct_dir(args.account)
    cp = {"task": args.task, "step": args.step, "ts": now_iso(),
          "unverified_action": bool(args.unverified),
          "note": "aksi tak-terverifikasi: cek keadaan dulu sebelum mengulang" if args.unverified else ""}
    write_json(d / "runs" / f"checkpoint-{args.task}.json", cp)
    write_json(d / "runs" / "heartbeat.json", {"ts": now_iso(), "task": args.task, "step": args.step})
    log_event(d, "checkpoint", **cp)
    print(json.dumps({"result": "OK", **cp}, ensure_ascii=False))

def cmd_task_resume(args):
    d = acct_dir(args.account)
    cp = read_json(d / "runs" / f"checkpoint-{args.task}.json")
    if not cp:
        print(json.dumps({"result": "NO_CHECKPOINT", "task": args.task})); return
    print(json.dumps({"result": "RESUME", **cp,
                      "next": "cek keadaan dulu, JANGAN ulangi aksi tak-terverifikasi" if cp.get("unverified_action")
                              else "lanjut dari langkah sesudah checkpoint"}, ensure_ascii=False))

def cmd_task_end(args):
    d = acct_dir(args.account)
    at = active_task(d) or {}
    try:
        (d / "runs" / "active-task.json").unlink()
    except Exception:
        pass
    outcome = {"success": "success", "failure": "failure", "challenge": "challenge",
               "timeout": "failure"}[args.outcome]
    if args.outcome == "timeout":
        bump_metric(d, "timeout")
    b = breaker_record(d, outcome, args.detail)
    snap = None
    if args.outcome == "success" and not scoped_processes(d):
        snap = do_backup(d, reason="post-success")
    log_event(d, "task_end", task=args.task, outcome=args.outcome, clean_close=True)
    print(json.dumps({"result": "OK", "task": args.task, "outcome": args.outcome,
                      "breaker": b.get("status"), "snapshot_post_success": snap,
                      "clean_close": True}, ensure_ascii=False))

def queue_path(d):
    return Path(d) / "runs" / "queue.json"

def cmd_queue_add(args):
    d = acct_dir(args.account)
    q = read_json(queue_path(d), []) or []
    q.append({"task": args.task, "priority": args.priority, "queued_at": time.time(),
              "max_wait_sec": args.max_wait, "waiter_heartbeat": now_iso()})
    write_json(queue_path(d), q)
    print(json.dumps({"result": "QUEUED", "position_hint": len(q), "task": args.task,
                      "priority": args.priority, "max_wait_sec": args.max_wait}))

def cmd_queue_list(args):
    d = acct_dir(args.account)
    q = read_json(queue_path(d), []) or []
    now = time.time()
    rows = []
    for item in q:
        waited = now - item.get("queued_at", now)
        # Anti-starvation: prioritas efektif naik seiring waktu tunggu.
        eff = item.get("priority", 5) - waited / 600
        rows.append({**item, "waited_sec": round(waited), "effective_priority": round(eff, 2),
                     "expired": bool(item.get("max_wait_sec") and waited > item["max_wait_sec"])})
    rows.sort(key=lambda r: (r["effective_priority"], r["queued_at"]))
    print(json.dumps(rows, indent=2, ensure_ascii=False))

def cmd_queue_next(args):
    d = acct_dir(args.account)
    q = read_json(queue_path(d), []) or []
    now = time.time()
    kept, skipped = [], []
    for item in q:
        waited = now - item.get("queued_at", now)
        if item.get("max_wait_sec") and waited > item["max_wait_sec"]:
            skipped.append({**item, "waited_sec": round(waited), "skip_reason": "batas tunggu adaptif lewat"})
        else:
            kept.append(item)
    for sk in skipped:
        bump_metric(d, "queue_skip")
        log_event(d, "queue_skip", **sk)
    kept.sort(key=lambda r: (r.get("priority", 5) - (now - r.get("queued_at", now)) / 600, r.get("queued_at", 0)))
    nxt = kept.pop(0) if kept else None
    write_json(queue_path(d), kept)
    print(json.dumps({"result": "NEXT" if nxt else "EMPTY", "next": nxt, "skipped": skipped},
                     ensure_ascii=False))

def cmd_timeouts(args):
    d = acct_dir(args.account)
    cfg = adapter_of(d)
    retry = cfg.get("retry") or {}
    rng = random.Random(args.seed)
    delays = [round(retry.get("base_backoff_sec", 5) * (2 ** i) + rng.uniform(0, retry.get("jitter_sec", 3)), 2)
              for i in range(retry.get("max_retries", 2))]
    print(json.dumps({"account": args.account, "timeouts_sec": cfg.get("timeouts_sec"),
                      "retry": retry, "retry_delays_sec": delays,
                      "watchdog": cfg.get("watchdog"), "circuit_breaker": cfg.get("circuit_breaker")},
                     indent=2, ensure_ascii=False))

def cmd_drill(args):
    """Latihan restore berkala di salinan + verifikasi salinan kedua."""
    d = acct_dir(args.account)
    res = do_test_restore(d)
    sc = second_copy_dir(d)
    sc_ok = None
    if sc:
        sc_ok, sc_msg = verify_manifest(sc, read_json(sc / "manifest.json"))
    ok = res.get("result") == "OK" and sc_ok is not False
    bump_metric(d, "drill_ok" if ok else "drill_fail")
    log_event(d, "drill", ok=ok, primary=res, second_copy_ok=sc_ok)
    print(json.dumps({"result": "OK" if ok else "FAILED", "drill": res,
                      "second_copy_verified": sc_ok}, ensure_ascii=False))

def cmd_delete_snapshot(args):
    d = acct_dir(args.account)
    if args.confirm != args.account:
        print(json.dumps({"result": "REFUSED", "reason": "hapus snapshot butuh konfirmasi eksplisit bernama akun"})); return 7
    if args.snapshot == immutable_backup_name(d):
        print(json.dumps({"result": "REFUSED", "reason": "snapshot immutable tidak boleh dihapus"})); return 7
    target = Path(d) / "backups" / args.snapshot
    if not target.is_dir() or not args.snapshot.startswith("logged-in-"):
        print(json.dumps({"result": "REFUSED", "reason": "snapshot tidak ditemukan"})); return 7
    shutil.rmtree(target)
    log_event(d, "delete_snapshot", snapshot=args.snapshot)
    print(json.dumps({"result": "OK", "deleted": args.snapshot}))

def cmd_delete_profile(args):
    print(json.dumps({"result": "REFUSED",
                      "reason": "folder profil akun tidak pernah dihapus penjaga; hapus manual oleh user di luar alat bila benar-benar mau"}))
    return 7

def cmd_metrics(args):
    d = acct_dir(args.account)
    m = read_json(metrics_path(d), {}) or {}
    total = m.get("success", 0) + m.get("failure", 0)
    print(json.dumps({"account": args.account, "metrics": m,
                      "success_rate": round(m.get("success", 0) / total, 3) if total else None,
                      "breaker": breaker_of(d), "load_gate": load_gate()}, indent=2, ensure_ascii=False))

def cmd_sync_registry(args):
    """Registri anti-hilang: semua akun + slot planned cloud, satu file."""
    r = root(); accounts = []
    if r.is_dir():
        for d in sorted(r.iterdir()):
            cfg = read_json(d / "config.json")
            if cfg:
                st = read_json(d / "state.json", {}) or {}
                accounts.append({"account": d.name, "platform": cfg.get("platform"),
                                 "username": cfg.get("username"), "home": cfg.get("home"),
                                 "mode": cfg.get("mode"), "state": st.get("state"),
                                 "latest_snapshot": (latest_backup(d).name if latest_backup(d) else None),
                                 "immutable_snapshot": immutable_backup_name(d),
                                 "second_copy": bool(second_copy_dir(d))})
    planned = []
    cloud_reg = Path(os.environ.get("SOCIAL_GUARD_CLOUD_REGISTRY",
                     str(Path.home() / "workspace" / "tools" / "cloud-session-guard" / "registry.json")))
    creg = read_json(cloud_reg, {}) or {}
    for entry in creg.get("sessions", creg.get("entries", [])) if isinstance(creg, dict) else []:
        if isinstance(entry, dict) and "planned" in str(entry.get("mode", "")):
            planned.append({"id": entry.get("id"), "platform": entry.get("platform") or entry.get("site"),
                            "username": entry.get("username") or entry.get("expected_account"),
                            "mode": entry.get("mode")})
    reg = {"updated": now_iso(), "accounts": accounts, "planned_cloud_slots": planned,
           "note": "Sinkron baca-saja dengan planned-silent cloud-session-guard; registri cloud tidak diubah."}
    write_json(r / "registry.json", reg)
    print(json.dumps(reg, indent=2, ensure_ascii=False))

def cmd_self_test(args):
    plats = load_platforms()
    checks = {}
    for name, plat in plats.items():
        checks[name] = all(k in plat for k in ("timeouts_sec", "retry", "watchdog", "circuit_breaker", "kick_signs"))
    ok = all(checks.values())
    print(json.dumps({"result": "OK" if ok else "FAILED", "platforms_v2_complete": checks,
                      "load_gate": load_gate(), "backup_root": str(backup_root())},
                     indent=2, ensure_ascii=False))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description="Penjaga sesi media sosial generik per akun")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init-account"); p.add_argument("platform"); p.add_argument("username")
    p.add_argument("--home", choices=["vm", "cloud"], default=None); p.set_defaults(fn=cmd_init)
    p = sub.add_parser("list"); p.set_defaults(fn=cmd_list)
    p = sub.add_parser("status"); p.add_argument("account", nargs="?"); p.set_defaults(fn=cmd_status)
    p = sub.add_parser("verify"); p.add_argument("account"); p.set_defaults(fn=cmd_verify)
    p = sub.add_parser("record-state"); p.add_argument("account"); p.add_argument("state")
    p.add_argument("--detail", default=""); p.set_defaults(fn=cmd_record_state)
    p = sub.add_parser("heartbeat"); p.add_argument("account")
    p.add_argument("--step", default=None); p.add_argument("--task", default=None)
    p.add_argument("--pid", type=int, default=None); p.set_defaults(fn=cmd_heartbeat)
    p = sub.add_parser("backup"); p.add_argument("account")
    p.add_argument("--reason", choices=["login", "pre-risk", "post-success", "periodic"], default="periodic")
    p.add_argument("--verified-login", action="store_true",
                   help="hanya bila login baru saja terverifikasi read-only oleh agen")
    p.set_defaults(fn=lambda a: with_lock(acct_dir(a.account), lambda: do_backup(acct_dir(a.account), a.verified_login, a.reason)))
    p = sub.add_parser("test-restore"); p.add_argument("account")
    p.set_defaults(fn=lambda a: with_lock(acct_dir(a.account), lambda: do_test_restore(acct_dir(a.account))))
    p = sub.add_parser("restore"); p.add_argument("account")
    p.set_defaults(fn=lambda a: with_lock(acct_dir(a.account), lambda: do_restore(acct_dir(a.account))))
    p = sub.add_parser("check-and-repair"); p.add_argument("account"); p.set_defaults(fn=cmd_check_and_repair)
    p = sub.add_parser("watchdog"); p.add_argument("account")
    p.add_argument("--slow-sec", type=float, default=None); p.add_argument("--stuck-sec", type=float, default=None)
    p.set_defaults(fn=cmd_watchdog)
    p = sub.add_parser("task-begin"); p.add_argument("account"); p.add_argument("task")
    p.add_argument("--priority", type=int, default=5); p.add_argument("--stuck-sec", type=float, default=None)
    p.set_defaults(fn=cmd_task_begin)
    p = sub.add_parser("task-checkpoint"); p.add_argument("account"); p.add_argument("task"); p.add_argument("step")
    p.add_argument("--unverified", action="store_true"); p.set_defaults(fn=cmd_task_checkpoint)
    p = sub.add_parser("task-resume"); p.add_argument("account"); p.add_argument("task"); p.set_defaults(fn=cmd_task_resume)
    p = sub.add_parser("task-end"); p.add_argument("account"); p.add_argument("task")
    p.add_argument("outcome", choices=["success", "failure", "challenge", "timeout"])
    p.add_argument("--detail", default=""); p.set_defaults(fn=cmd_task_end)
    p = sub.add_parser("queue-add"); p.add_argument("account"); p.add_argument("task")
    p.add_argument("--priority", type=int, default=5); p.add_argument("--max-wait", type=float, default=None)
    p.set_defaults(fn=cmd_queue_add)
    p = sub.add_parser("queue-list"); p.add_argument("account"); p.set_defaults(fn=cmd_queue_list)
    p = sub.add_parser("queue-next"); p.add_argument("account"); p.set_defaults(fn=cmd_queue_next)
    p = sub.add_parser("timeouts"); p.add_argument("account"); p.add_argument("--seed", type=int, default=42)
    p.set_defaults(fn=cmd_timeouts)
    p = sub.add_parser("drill"); p.add_argument("account")
    p.set_defaults(fn=cmd_drill)
    p = sub.add_parser("delete-snapshot"); p.add_argument("account"); p.add_argument("snapshot")
    p.add_argument("--confirm", default=""); p.set_defaults(fn=cmd_delete_snapshot)
    p = sub.add_parser("delete-profile"); p.add_argument("account")
    p.add_argument("--confirm", default=""); p.set_defaults(fn=cmd_delete_profile)
    p = sub.add_parser("metrics"); p.add_argument("account"); p.set_defaults(fn=cmd_metrics)
    p = sub.add_parser("load-gate"); p.set_defaults(fn=lambda a: print(json.dumps(load_gate(), ensure_ascii=False)))
    p = sub.add_parser("sync-registry"); p.set_defaults(fn=cmd_sync_registry)
    p = sub.add_parser("self-test"); p.set_defaults(fn=cmd_self_test)
    args = ap.parse_args()
    rc = args.fn(args)
    sys.exit(rc or 0)


if __name__ == "__main__":
    main()
