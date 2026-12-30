#!/usr/bin/env python3
"""X session keeper v2 — multi-route state machine.

The browser checks themselves run via the cron agent (cloud profiles live
outside the VM) plus x_vm_profile_check.py (VM persistent profile through
the phone-egress residential route). This tool is the keeper's brain:
it records verified outcomes per route, tracks streaks, computes backoff
so a blocked IP is not hammered, and decides what is worth reporting.

Statuses:
  alive           session verified on a route (no login needed)
  repaired        session was gone, login-once restored it
  ip_blocked      403 / access denied before any login page (IP block,
                  NOT proof the session died) — never retry login here
  login_required  X opened, session gone, login page shown
  challenge       verification/CAPTCHA/cooldown wall
  failed          other verified failure
  skipped         probe intentionally skipped (backoff / route down)

Usage:
  x_cloud_keeper.py record <status> [--route cloud1|cloud2|phone_vm|device] [detail...]
  x_cloud_keeper.py plan      # JSON: what the next run should do
  x_cloud_keeper.py status    # JSON state
  x_cloud_keeper.py selftest  # offline state-machine test, touches nothing real
"""
import fcntl
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

BASE = Path(__file__).parent
STATE = BASE / "state.json"
LOG = BASE / "keeper.log"
LOCK = BASE / ".keeper.lock"
TZ = ZoneInfo("Asia/Jakarta")
STATUSES = {"alive", "repaired", "ip_blocked", "login_required",
            "challenge", "failed", "skipped"}
ROUTES = {"cloud1", "cloud2", "phone_vm", "device", "unknown"}


def now_dt():
    return datetime.now(TZ)


def now():
    return now_dt().isoformat(timespec="seconds")


def default_state():
    return {
        "version": 2,
        "account": "@celbab1111",
        "checks": 0, "repairs": 0, "failures": 0,
        "by_status": {}, "by_route": {},
        "last_check": None, "last_status": None, "last_detail": "",
        "last_route": None, "last_alive": None, "last_alive_route": None,
        "last_ip_blocked": None, "last_login_required": None,
        "consecutive_ip_blocked": 0, "consecutive_failures": 0,
        "next_probe_after": None, "history": [],
    }


def load(path=STATE):
    s = default_state()
    if Path(path).exists():
        try:
            old = json.loads(Path(path).read_text())
            s.update(old)
            s["version"] = 2
            for k, v in default_state().items():
                s.setdefault(k, v)
        except Exception:
            pass
    return s


def save(s, path=STATE):
    path = Path(path)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    with os.fdopen(fd, "w") as f:
        json.dump(s, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def backoff_hours(consecutive_ip_blocked):
    """IP blocks do not heal by hammering; space probes out, cap 12 h so an
    unblock window is still caught the same day."""
    if consecutive_ip_blocked <= 1:
        return 0
    if consecutive_ip_blocked == 2:
        return 6
    return 12


def record(status, detail="", route="unknown", path=STATE, log_path=LOG):
    if status not in STATUSES:
        raise ValueError(f"unknown status {status!r}; use one of {sorted(STATUSES)}")
    if route not in ROUTES:
        route = "unknown"
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        s = load(path)
        prev_status = s.get("last_status")
        s["checks"] += 1
        s["last_check"] = now()
        if status == "skipped":
            # A skipped route must not mask the real last outcome.
            s["last_skipped"] = {"time": now(), "route": route,
                                 "detail": detail[:300]}
        else:
            s["last_status"] = status
            s["last_detail"] = detail
            s["last_route"] = route
        s["by_status"][status] = s["by_status"].get(status, 0) + 1
        r = s["by_route"].setdefault(route, {})
        r[status] = r.get(status, 0) + 1
        r["last_check"] = now()
        if status == "repaired":
            s["repairs"] += 1
        if status in ("failed", "ip_blocked", "challenge", "login_required"):
            s["failures"] += 1
            s["consecutive_failures"] += 1
        if status in ("alive", "repaired"):
            s["last_alive"] = now()
            s["last_alive_route"] = route
            s["consecutive_ip_blocked"] = 0
            s["consecutive_failures"] = 0
            s["next_probe_after"] = None
        elif status == "ip_blocked":
            s["last_ip_blocked"] = now()
            s["consecutive_ip_blocked"] += 1
            hours = backoff_hours(s["consecutive_ip_blocked"])
            s["next_probe_after"] = (
                (now_dt() + timedelta(hours=hours)).isoformat(timespec="seconds")
                if hours else None)
        elif status == "login_required":
            s["last_login_required"] = now()
            s["consecutive_ip_blocked"] = 0
            s["next_probe_after"] = None
        elif status == "challenge":
            # Cooldown walls punish retries: back off a full cycle.
            s["next_probe_after"] = (now_dt() + timedelta(hours=6)).isoformat(
                timespec="seconds")
        entry = {"time": now(), "status": status, "route": route,
                 "detail": detail[:300]}
        s["history"] = (s.get("history") or [])[-49:] + [entry]
        # Report only on a state change worth the user's attention.
        s["report_worthy"] = bool(
            status in ("repaired", "login_required")
            or (status == "alive" and prev_status not in ("alive", None))
            or (status == "ip_blocked" and prev_status in ("alive", "repaired"))
            or (status == "challenge" and prev_status != "challenge"))
        save(s, path)
        if log_path:
            with open(log_path, "a") as f:
                f.write(f"{now()} {status} route={route} {detail}\n")
        return s


def plan(path=STATE):
    s = load(path)
    nxt = s.get("next_probe_after")
    probe_due = True
    if nxt:
        try:
            probe_due = now_dt() >= datetime.fromisoformat(nxt)
        except Exception:
            probe_due = True
    return {
        "account": s["account"],
        "probe_due": probe_due,
        "next_probe_after": nxt,
        "last_status": s.get("last_status"),
        "last_alive": s.get("last_alive"),
        "last_alive_route": s.get("last_alive_route"),
        "consecutive_ip_blocked": s.get("consecutive_ip_blocked", 0),
        "routes_in_order": ["cloud1", "cloud2", "phone_vm"],
        "rules": [
            "cloud1 403 -> try cloud2 once (different egress), never login on 403",
            "login page without 403 -> login once via Secure Vault, verify @celbab1111",
            "both clouds 403 -> scan phone egress; if proxy alive run x_vm_profile_check.py",
            "report only report_worthy state changes; same 403 again = silent",
        ],
    }


def selftest():
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "state.json"
        record("alive", "home ok", "cloud1", p, None)
        s = record("ip_blocked", "403", "cloud1", p, None)
        assert s["report_worthy"] is True and s["consecutive_ip_blocked"] == 1
        s = record("ip_blocked", "403", "cloud2", p, None)
        assert s["report_worthy"] is False and s["next_probe_after"]
        assert plan(p)["probe_due"] is False
        s = record("alive", "home ok", "cloud2", p, None)
        assert s["report_worthy"] is True and s["consecutive_ip_blocked"] == 0
        assert plan(p)["probe_due"] is True
        s = record("login_required", "login page", "cloud1", p, None)
        assert s["report_worthy"] is True
        s = record("repaired", "login once ok", "cloud1", p, None)
        assert s["repairs"] == 1 and s["last_alive_route"] == "cloud1"
        s = record("skipped", "phone_proxy_dead", "phone_vm", p, None)
        assert s["last_status"] == "repaired" and s["last_skipped"]["route"] == "phone_vm"
    print("selftest OK")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "record" and len(args) >= 2:
        status, rest, route = args[1], [], "unknown"
        i = 2
        while i < len(args):
            if args[i] == "--route" and i + 1 < len(args):
                route = args[i + 1]
                i += 2
            else:
                rest.append(args[i])
                i += 1
        print(json.dumps(record(status, " ".join(rest), route),
                         indent=2, ensure_ascii=False))
    elif args and args[0] == "plan":
        print(json.dumps(plan(), indent=2, ensure_ascii=False))
    elif args and args[0] == "selftest":
        sys.exit(selftest())
    else:
        print(json.dumps(load(), indent=2, ensure_ascii=False))
