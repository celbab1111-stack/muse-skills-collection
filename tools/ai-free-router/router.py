#!/usr/bin/env python3
"""
ai-free-router — router AI gratis untuk VM ini.

Tujuan: tugas AI tidak berhenti hanya karena satu provider kena rate limit.
Provider dipilih dari katalog aifree.dev (providers.json, dicek 11 Des 2026).
Yang sudah aktif: Gemini lewat wrapper Secure Vault custom.gemini.
Provider lain berstatus pending_signup sampai user menyetujui pendaftaran
sekali dan API key disimpan lewat Secure Vault sebagai custom connector.
Router tidak pernah menyimpan, mencetak, atau mencatat API key, dan tidak
mencatat isi prompt.

Perintah:
  list                     daftar provider + limit + status
  status                   provider siap, pemakaian hari ini, cooldown
  plan --rpd N [--rpm N]   kalkulator rate-limit: siapa yang cukup, kombinasi
  ask "prompt"             kirim ke provider aktif pertama yang siap;
                           429/503/timeout -> cooldown -> provider berikut
  ask "prompt" --dry-run   tunjukkan urutan routing tanpa memanggil API
  gpu                      kuota GPU gratis + rekomendasi
  selftest                 uji logika fallback tanpa jaringan/API
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CATALOG = HERE / "providers.json"
STATE = HERE / "state.json"
GEMINI_WRAPPER = Path.home() / "workspace/custom-connectors/custom.gemini/bin/gemini.py"
AGENTROUTER_WRAPPER = Path.home() / "workspace/custom-connectors/custom.agentrouter/bin/agentrouter.py"
COOLDOWN_SECONDS = 300  # 5 menit setelah 429/503


def load_catalog():
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def load_state():
    if STATE.exists():
        try:
            return json.loads(STATE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"usage": {}, "cooldown_until": {}, "events": []}


def save_state(state):
    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def today():
    return date.today().isoformat()


def usage_today(state, provider_id):
    return state.get("usage", {}).get(today(), {}).get(provider_id, 0)


def in_cooldown(state, provider_id):
    until = state.get("cooldown_until", {}).get(provider_id, 0)
    return time.time() < until


def record(state, provider_id, ok, detail):
    day = state.setdefault("usage", {}).setdefault(today(), {})
    if ok:
        day[provider_id] = day.get(provider_id, 0) + 1
    state.setdefault("events", []).append({
        "ts": datetime.now(timezone.utc).isoformat(),
        "provider": provider_id,
        "ok": ok,
        "detail": detail[:200],
    })
    state["events"] = state["events"][-200:]


def providers_sorted(catalog):
    return sorted(catalog["providers"], key=lambda p: p["priority"])


def adapter_ready(provider):
    if provider["status"] != "active":
        return False, provider.get("signup_next_step") or "pending signup"
    if provider["adapter"] == "agentrouter_wrapper":
        if AGENTROUTER_WRAPPER.exists():
            return True, "wrapper custom.agentrouter ada"
        return False, "wrapper custom.agentrouter tidak ditemukan"
    if provider["adapter"] == "connector_wrapper":
        w = Path.home() / f"workspace/custom-connectors/custom.{provider['id']}/bin/{provider['id']}.py"
        if w.exists():
            return True, f"wrapper custom.{provider['id']} ada"
        return False, f"wrapper custom.{provider['id']} tidak ditemukan"
    if provider["adapter"] == "gemini_wrapper":
        if GEMINI_WRAPPER.exists():
            return True, "wrapper custom.gemini ada"
        return False, "wrapper custom.gemini tidak ditemukan"
    if provider["adapter"] == "openai_compatible":
        # Key hanya boleh datang dari wrapper Secure Vault sebagai env
        # sesaat untuk proses ini; router tidak menyimpan/mencetaknya.
        env_key = provider.get("env_key")
        if env_key and os.environ.get(env_key):
            if "{account_id}" in (provider.get("base_url") or "") and not os.environ.get("CLOUDFLARE_ACCOUNT_ID"):
                return False, "CLOUDFLARE_ACCOUNT_ID belum ada"
            return True, f"{env_key} tersedia dari wrapper (nilai tidak ditampilkan)"
        return False, f"{env_key} belum tersedia; selesaikan pendaftaran + Secure Vault dulu"
    return False, "adapter belum dikonfigurasi"


def over_daily_cap(state, provider):
    rpd = provider.get("rpd")
    if rpd is None:
        return False
    return usage_today(state, provider["id"]) >= rpd


def cmd_list(args):
    catalog = load_catalog()
    print(f"Sumber: {catalog['source']} (dicek {catalog['checked']})")
    print("Limit adalah limit free tier yang dipublikasikan; bisa berubah.")
    print()
    for p in providers_sorted(catalog):
        rpm = p["rpm"] if p["rpm"] is not None else "-"
        rpd = p["rpd"] if p["rpd"] is not None else "-"
        card = "perlu kartu" if p["card_required"] else "tanpa kartu"
        print(f"{p['priority']}. [{p['status']}] {p['name']}")
        print(f"   model: {p['model']} | context: {p['context'] or '-'} | RPM: {rpm} | RPD: {rpd} | {card}")
        print(f"   {p['notes']}")
    return 0


def cmd_status(args):
    catalog = load_catalog()
    state = load_state()
    ready = 0
    for p in providers_sorted(catalog):
        ok, why = adapter_ready(p)
        cool = in_cooldown(state, p["id"])
        used = usage_today(state, p["id"])
        cap = p["rpd"] if p["rpd"] is not None else "tidak dipublikasikan"
        state_label = "SIAP" if ok and not cool else ("COOLDOWN" if ok and cool else "BELUM AKTIF")
        if ok and not cool:
            ready += 1
        print(f"[{state_label}] {p['name']} — pakai hari ini: {used}/{cap} — {why}")
    print()
    print(f"Provider siap sekarang: {ready}")
    if ready == 0:
        print("Tidak ada provider siap. Periksa wrapper Gemini / tunggu cooldown selesai.")
    pending = [p["name"] for p in providers_sorted(catalog) if p["status"] != "active"]
    if pending:
        print("Menunggu pendaftaran sekali (persetujuan user): " + ", ".join(pending))
    return 0


def daily_capacity(provider):
    """Kapasitas request/hari yang bisa dipertanggungjawabkan dari data katalog.
    RPD eksplisit dipakai apa adanya. RPM saja TIDAK dikali 1440 karena
    batas harian lain (mis. Neurons Cloudflare) biasanya jauh lebih kecil."""
    return provider.get("rpd")


def cmd_plan(args):
    catalog = load_catalog()
    need_rpd = args.rpd
    print(f"Kebutuhan: {need_rpd} request/hari" + (f", {args.rpm} request/menit" if args.rpm else ""))
    print()
    known = []
    for p in providers_sorted(catalog):
        cap = daily_capacity(p)
        rpm_ok = True
        if args.rpm and p["rpm"] is not None and p["rpm"] < args.rpm:
            rpm_ok = False
        if cap is None:
            print(f"- {p['name']} [{p['status']}]: RPD tidak dipublikasikan, tidak dihitung sebagai jaminan.")
        else:
            known.append((p, cap))
            cukup = "CUKUP SENDIRI" if cap >= need_rpd and rpm_ok else "tidak cukup sendiri"
            print(f"- {p['name']} [{p['status']}]: {cap} request/hari, {cukup}, sisa {max(cap - need_rpd, 0)}")
    active_known = sum(cap for p, cap in known if p["status"] == "active")
    all_known = sum(cap for p, cap in known)
    print()
    print(f"Total kapasitas RPD terpublikasi, provider aktif saja: {active_known}/hari")
    print(f"Total bila semua pending diaktifkan: {all_known}/hari")
    if all_known >= need_rpd:
        print("Kombinasi provider di katalog cukup untuk kebutuhan itu (setelah pending diaktifkan).")
    else:
        print("Kombinasi di katalog belum cukup; kurangi request, naikkan tier, atau tambah provider.")
    print("Catatan: Gemini aktif sekarang RPD-nya tidak dipublikasikan di katalog, jadi tidak dihitung di total di atas.")
    return 0


def call_gemini(prompt, provider=None):
    """Return (ok, text_or_error, is_rate_limit)."""
    try:
        proc = subprocess.run(
            [sys.executable, str(GEMINI_WRAPPER), "generate", prompt],
            capture_output=True, text=True, timeout=120,
        )
    except subprocess.TimeoutExpired:
        return False, "timeout 120 detik", True
    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    combined = f"{out}\n{err}".lower()
    if proc.returncode == 0 and out:
        return True, out, False
    rate = any(s in combined for s in ("429", "rate limit", "quota", "high demand", "503", "resource_exhausted"))
    return False, (err or out or f"exit {proc.returncode}")[:500], rate


def call_agentrouter(prompt, provider=None):
    try:
        proc = subprocess.run([sys.executable, str(AGENTROUTER_WRAPPER), "ask", prompt],
                              capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        return False, "timeout 180 detik", True
    out=(proc.stdout or "").strip(); err=(proc.stderr or "").strip()
    if proc.returncode==0 and out and not out.startswith("{\"error\""):
        return True, out, False
    combined=f"{out}\n{err}".lower()
    rate=any(x in combined for x in ("429","rate limit","quota","503"))
    return False, (err or out or f"exit {proc.returncode}")[:500], rate


def call_openai_compatible(prompt, provider=None):
    """Adapter generik OpenAI-compatible (Groq/Scaleway/NVIDIA/Cloudflare).
    Key dibaca hanya dari environment proses ini, yang diisi wrapper
    Secure Vault. Tidak pernah dicatat atau dicetak."""
    provider = provider or {}
    env_key = provider.get("env_key")
    key = os.environ.get(env_key or "")
    if not key:
        return False, f"{env_key} tidak tersedia", False
    base = (provider.get("base_url") or "").rstrip("/")
    if "{account_id}" in base:
        account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
        if not account_id:
            return False, "CLOUDFLARE_ACCOUNT_ID tidak tersedia", False
        base = base.replace("{account_id}", account_id)
    model = (provider.get("model") or "").split(" / ")[0].strip()
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{base}/chat/completions", data=body, method="POST",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:500]
        return False, f"HTTP {e.code}: {detail}", e.code in (429, 503)
    except Exception as e:  # timeout / jaringan: anggap sementara, cooldown
        return False, f"{type(e).__name__}: {e}"[:500], True
    try:
        text = data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, AttributeError):
        return False, "respons tidak berisi choices[0].message.content", False
    return (True, text, False) if text else (False, "respons kosong", False)


def call_connector_wrapper(prompt, provider=None):
    provider = provider or {}
    w = Path.home() / f"workspace/custom-connectors/custom.{provider.get('id')}/bin/{provider.get('id')}.py"
    try:
        proc = subprocess.run([sys.executable, str(w), "ask", prompt], capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        return False, "timeout 180 detik", True
    out=(proc.stdout or "").strip(); err=(proc.stderr or "").strip()
    if proc.returncode==0 and out and not out.startswith("HTTP "):
        return True, out, False
    combined=f"{out}\n{err}".lower()
    rate=any(x in combined for x in ("429","rate limit","quota","503"))
    return False, (err or out or f"exit {proc.returncode}")[:500], rate


ADAPTERS = {"gemini_wrapper": call_gemini, "agentrouter_wrapper": call_agentrouter, "openai_compatible": call_openai_compatible, "connector_wrapper": call_connector_wrapper}


def route(prompt, dry_run=False, adapters=None, catalog=None, state=None, persist=True):
    """Logika routing inti, bisa diuji selftest dengan adapter palsu."""
    catalog = catalog or load_catalog()
    state = state if state is not None else load_state()
    adapters = adapters or ADAPTERS
    attempts = []
    for p in providers_sorted(catalog):
        ok_ready, why = adapter_ready(p) if adapters is ADAPTERS else (p["status"] == "active", "test")
        if not ok_ready:
            attempts.append((p["id"], "skip", why))
            continue
        if in_cooldown(state, p["id"]):
            attempts.append((p["id"], "skip", "cooldown"))
            continue
        if over_daily_cap(state, p):
            attempts.append((p["id"], "skip", "cap harian tercapai"))
            continue
        if dry_run:
            attempts.append((p["id"], "would_call", p["model"]))
            return True, f"[dry-run] akan memanggil {p['name']} ({p['model']})", attempts, state
        fn = adapters.get(p["adapter"])
        if fn is None:
            attempts.append((p["id"], "skip", "adapter tidak ada"))
            continue
        try:
            ok, text, is_rate = fn(prompt, p)
        except TypeError:
            ok, text, is_rate = fn(prompt)
        attempts.append((p["id"], "ok" if ok else "fail", text[:200] if not ok else ""))
        record(state, p["id"], ok, "ok" if ok else text)
        if ok:
            if persist:
                save_state(state)
            return True, text, attempts, state
        if is_rate:
            state.setdefault("cooldown_until", {})[p["id"]] = time.time() + COOLDOWN_SECONDS
    if persist:
        save_state(state)
    return False, "Semua provider aktif gagal / tidak siap. Lihat status untuk langkah berikutnya.", attempts, state


def cmd_ask(args):
    ok, text, attempts, _ = route(args.prompt, dry_run=args.dry_run)
    for pid, result, detail in attempts:
        if result != "ok":
            print(f"[{pid}] {result}: {detail}", file=sys.stderr)
    print(text)
    return 0 if ok else 1


def cmd_gpu(args):
    catalog = load_catalog()
    for g in catalog["gpu_quotas"]:
        print(f"- {g['service']}: {g['free_allowance']} | sesi maks: {g['max_session']} | reset: {g['resets']}")
        print(f"  {g['notes']}")
    print()
    print("Rekomendasi: Kaggle untuk tugas GPU berat terjadwal (30 jam/minggu).")
    print("VM ini jadi pengatur; GPU gratis yang mengerjakan. Akun Kaggle/Colab tetap butuh login sekali dengan persetujuan user.")
    return 0


def cmd_selftest(args):
    catalog = {"providers": [
        {"id": "a", "name": "A", "model": "m-a", "priority": 1, "status": "active",
         "adapter": "fake_a", "rpd": 10, "rpm": 5, "context": None, "card_required": False, "notes": ""},
        {"id": "b", "name": "B", "model": "m-b", "priority": 2, "status": "active",
         "adapter": "fake_b", "rpd": 10, "rpm": 5, "context": None, "card_required": False, "notes": ""},
        {"id": "c", "name": "C", "model": "m-c", "priority": 3, "status": "pending_signup",
         "adapter": "fake_c", "rpd": 10, "rpm": 5, "context": None, "card_required": False, "notes": ""},
    ], "gpu_quotas": []}
    state = {"usage": {}, "cooldown_until": {}, "events": []}
    adapters = {
        "fake_a": lambda prompt: (False, "429 rate limit", True),
        "fake_b": lambda prompt: (True, "jawaban dari B", False),
        "fake_c": lambda prompt: (True, "tidak boleh terpanggil", False),
    }
    ok, text, attempts, state = route("halo", adapters=adapters, catalog=catalog, state=state, persist=False)
    assert ok and text == "jawaban dari B", (ok, text)
    assert attempts[0][1] == "fail" and attempts[1][1] == "ok", attempts
    assert in_cooldown(state, "a"), "provider A harus cooldown setelah 429"
    assert usage_today(state, "b") == 1
    # Routing kedua: A cooldown, langsung ke B.
    ok2, text2, attempts2, _ = route("halo lagi", adapters=adapters, catalog=catalog, state=state, persist=False)
    assert ok2 and attempts2[0] == ("a", "skip", "cooldown"), attempts2
    print("selftest OK: 429 di provider pertama -> cooldown -> fallback provider kedua berhasil; pending tidak dipanggil.")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Router AI gratis VM (katalog aifree.dev)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    sub.add_parser("status")
    p_plan = sub.add_parser("plan")
    p_plan.add_argument("--rpd", type=int, required=True)
    p_plan.add_argument("--rpm", type=int, default=None)
    p_ask = sub.add_parser("ask")
    p_ask.add_argument("prompt")
    p_ask.add_argument("--dry-run", action="store_true")
    sub.add_parser("gpu")
    sub.add_parser("selftest")
    args = parser.parse_args()
    handlers = {"list": cmd_list, "status": cmd_status, "plan": cmd_plan,
                "ask": cmd_ask, "gpu": cmd_gpu, "selftest": cmd_selftest}
    return handlers[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
