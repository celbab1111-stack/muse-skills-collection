#!/usr/bin/env python3
"""Penjaga sesi cloud: registri + state machine anti-flap + riwayat.

Batas jujur: alat ini alarm + playbook. File profil cloud tidak bisa
diakses dari VM, jadi tidak ada snapshot/restore sesi cloud, tidak ada
login sendiri, dan tidak ada OTP/password/token yang diminta/disimpan.
Hasil cek datang dari agen browser lewat perintah record-check.
"""
import argparse, fcntl, json, os, random, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("CLOUD_GUARD_DATA", BASE))
REGISTRY = BASE / "registry.json"
STATE = DATA / "state.json"
HISTORY = DATA / "history.jsonl"

GOOD = {"logged_in"}
BAD = {"qr", "logged_out"}
NEUTRAL = {"blocked_403", "blank", "timeout", "error", "unknown"}
ALL_STATES = GOOD | BAD | NEUTRAL
SCORE = {"logged_in": 100, "blocked_403": 60, "blank": 40, "timeout": 40,
         "error": 30, "unknown": 50, "qr": 0, "logged_out": 0}


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_registry():
    return {s["id"]: s for s in json.loads(REGISTRY.read_text())["sessions"]}


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"sessions": {}}


def save_state(state):
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False))
    tmp.replace(STATE)


def append_history(entry):
    DATA.mkdir(parents=True, exist_ok=True)
    with HISTORY.open("a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def backoff_minutes(consecutive_bad):
    """Backoff eksponensial + jitter untuk cek berikutnya saat keadaan buruk."""
    base = min(360, 15 * (2 ** max(0, consecutive_bad - 1))) if consecutive_bad else 360
    return round(base * random.uniform(0.85, 1.15))


def record_check(session_id, observed, detail="", source="browser-agent"):
    registry = load_registry()
    if session_id not in registry:
        raise SystemExit(f"sesi tidak dikenal: {session_id}")
    if observed not in ALL_STATES:
        raise SystemExit(f"keadaan tidak dikenal: {observed}; pilihan: {sorted(ALL_STATES)}")
    reg = registry[session_id]
    DATA.mkdir(parents=True, exist_ok=True)
    lock_path = DATA / f".check-{reg['cloud_profile'].replace(' ', '_')}.lock"
    with lock_path.open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(json.dumps({"result": "SKIP_PARALLEL", "session": session_id,
                              "reason": "cek lain sedang jalan untuk profil ini"}))
            return 3
        state = load_state()
        prev = state["sessions"].get(session_id, {})
        prev_state = prev.get("state")
        consecutive_bad = prev.get("consecutive_bad", 0)
        if observed in BAD:
            consecutive_bad += 1
        elif observed in GOOD:
            consecutive_bad = 0
        # keadaan netral (403/blank/timeout) tidak menaikkan hitungan buruk:
        # 403 bukan logout, blank/timeout belum bukti sesi hilang.
        threshold = reg.get("alert_after_consecutive_bad") or 2
        silent = reg.get("mode") in {"silent-empty", "planned-silent"}
        transition = f"{prev_state or 'awal'}->{observed}" if prev_state != observed else None
        alert = False
        alert_reason = None
        if not silent and observed in BAD and consecutive_bad >= threshold \
                and not prev.get("alert_active"):
            alert = True
            alert_reason = (f"{reg['site']} profil {reg['cloud_profile']} "
                            f"terkonfirmasi {observed} {consecutive_bad} cek berurutan; "
                            f"butuh login QR user")
        recovered = bool(prev.get("alert_active") and observed in GOOD)
        entry = {
            "ts": now_iso(), "session": session_id, "observed": observed,
            "previous": prev_state, "transition": transition,
            "consecutive_bad": consecutive_bad, "detail": detail,
            "source": source, "alert": alert, "recovered": recovered,
        }
        append_history(entry)
        state["sessions"][session_id] = {
            "state": observed, "since": prev.get("since") if prev_state == observed else entry["ts"],
            "last_check": entry["ts"], "consecutive_bad": consecutive_bad,
            "health_score": SCORE[observed],
            "alert_active": bool((prev.get("alert_active") or alert) and observed not in GOOD),
            "next_check_in_minutes": backoff_minutes(consecutive_bad),
            "detail": detail,
        }
        save_state(state)
        print(json.dumps({"result": "RECORDED", **entry,
                          "health_score": SCORE[observed],
                          "next_check_in_minutes": state["sessions"][session_id]["next_check_in_minutes"],
                          "alert_reason": alert_reason}, ensure_ascii=False))
        return 0


def cmd_status(_args):
    registry, state = load_registry(), load_state()
    for sid, reg in registry.items():
        cur = state["sessions"].get(sid)
        if reg.get("mode") == "planned-silent":
            account = reg.get("expected_account") or "username belum diketahui"
            print(f"{sid}: RENCANA {reg['site']} {account} — belum aktif, "
                  f"tidak dicek berkala, tidak alert (profil {reg['cloud_profile']})")
        elif cur is None:
            print(f"{sid}: belum pernah dicek (mode {reg['mode']}, profil {reg['cloud_profile']})")
        else:
            print(f"{sid}: {cur['state']} skor {cur['health_score']} "
                  f"buruk-berurutan {cur['consecutive_bad']} "
                  f"alert {'AKTIF' if cur['alert_active'] else 'tidak'} "
                  f"cek terakhir {cur['last_check']}")
    return 0


def cmd_health(_args):
    registry, state = load_registry(), load_state()
    scores = [state["sessions"][sid]["health_score"]
              for sid, reg in registry.items()
              if reg["mode"] == "active" and sid in state["sessions"]]
    overall = round(sum(scores) / len(scores)) if scores else None
    print(json.dumps({"overall_health": overall, "sessions_checked": len(scores),
                      "note": "profil silent-empty dan rencana planned-silent tidak dihitung"}))
    return 0


def cmd_history(args):
    if not HISTORY.exists():
        print("(belum ada riwayat)")
        return 0
    lines = HISTORY.read_text().strip().splitlines()
    for line in lines[-args.limit:]:
        e = json.loads(line)
        print(f"{e['ts']} {e['session']} {e.get('transition') or e['observed']}"
              f"{' ALERT' if e.get('alert') else ''}{' PULIH' if e.get('recovered') else ''}"
              f" {e.get('detail','')}")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("health")
    h = sub.add_parser("history"); h.add_argument("--limit", type=int, default=20)
    r = sub.add_parser("record-check")
    r.add_argument("session"); r.add_argument("observed",
                   help="logged_in|qr|logged_out|blocked_403|blank|timeout|error|unknown")
    r.add_argument("--detail", default=""); r.add_argument("--source", default="browser-agent")
    args = p.parse_args()
    if args.cmd == "record-check":
        return record_check(args.session, args.observed, args.detail, args.source)
    return {"status": cmd_status, "health": cmd_health, "history": cmd_history}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
