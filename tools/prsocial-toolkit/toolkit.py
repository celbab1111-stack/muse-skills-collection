#!/usr/bin/env python3
"""prsocial-toolkit: perlengkapan terpadu mengatasi masalah pr.social.

Menggabungkan prsocial-fast (antrean + keadaan) dan telegram_proof.py
(bukti Telegram asli), plus pemeriksa kesehatan dan pencatat masalah+solusi.

Aturan tetap: follow/like/join gratis saja; tanpa hack menembus cooldown
atau slot, tanpa bukti palsu, jadwal run tiap 2 jam tidak diubah alat ini.
Cloud browser bawaan tidak bisa dipasangi software custom; toolkit hidup
di VM dan mengendalikan dari luar.

Satu perintah status:
    python3 ~/workspace/tools/prsocial-toolkit/toolkit.py
"""
import json, socket, subprocess, sys, time
from datetime import datetime, timezone, timedelta
from pathlib import Path

WIB = timezone(timedelta(hours=7))
ROOT = Path(__file__).parent
TOOLS = ROOT.parent
FAST = TOOLS / "prsocial-fast" / "fast.py"
FAST_STATE = TOOLS / "prsocial-fast" / "state" / "state.json"
TEMPLATE = TOOLS / "prsocial-fast" / "template-cloud.md"
PROOF = TOOLS / "prsocial-screenshot" / "telegram_proof.py"
RELAY_SCRIPT = TOOLS / "vm_browser_proxy.py"
PROFILE = Path.home() / "workspace" / "telegram-persistent-profile"
MASALAH = ROOT / "masalah.json"
LOG = ROOT / "state" / "masalah-log.jsonl"


def state():
    if FAST_STATE.exists():
        return json.loads(FAST_STATE.read_text())
    return {}


def relay_port_open():
    try:
        with socket.create_connection(("127.0.0.1", 8888), timeout=2):
            return True
    except OSError:
        return False


def relay_http_ok():
    """Uji sungguhan lewat relay; port terbuka saja belum cukup."""
    if not relay_port_open():
        return False
    r = subprocess.run(
        ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
         "-x", "http://127.0.0.1:8888", "--max-time", "10",
         "https://example.com/"],
        capture_output=True, text=True)
    return r.stdout.strip() == "200"


def telegram_profile_busy():
    """Sama seperti telegram_proof.profile_busy: hanya browser asli."""
    r = subprocess.run(
        ["pgrep", "-f",
         "user-data-dir=/home/hatch/workspace/telegram-persistent-profil[e]"],
        capture_output=True, text=True)
    for pid in r.stdout.split():
        try:
            comm = Path(f"/proc/{pid}/comm").read_text().strip().lower()
        except OSError:
            continue
        if "chrom" in comm or "headless" in comm:
            return True
    return False


def cooldown_info(st, now=None):
    now = now or datetime.now(WIB)
    cd = st.get("cooldown_instagram_until")
    if not cd:
        return ("tidak ada", None)
    until = datetime.fromisoformat(cd)
    if now < until:
        sisa = until - now
        jam, menit = divmod(int(sisa.total_seconds()) // 60, 60)
        return (f"AKTIF s.d. {until:%d %b %H:%M} WIB "
                f"(sisa {jam} jam {menit} menit)", until)
    return (f"selesai {until:%d %b %H:%M} WIB", until)


def health():
    st = state()
    cd_text, _ = cooldown_info(st)
    checks = [
        ("Relay VM 127.0.0.1:8888 (port)", relay_port_open(),
         "jalankan: toolkit.py fix-relay"),
        ("Relay VM tembus internet (example.com)", relay_http_ok(),
         "jalankan: toolkit.py fix-relay, lalu cek lagi"),
        ("Profil Telegram ada", PROFILE.exists(),
         "profil persisten @SIGMA393 hilang; jangan buat sesi kedua"),
        ("Profil Telegram bebas (tidak dipakai tugas lain)",
         not telegram_profile_busy(),
         "antre --wait-free; jangan salin profil / sesi kedua"),
        ("prsocial-fast (antrean+keadaan)", FAST.exists() and FAST_STATE.exists(),
         "periksa ~/workspace/tools/prsocial-fast/"),
        ("Template instruksi cloud", TEMPLATE.exists(),
         "periksa template-cloud.md"),
        ("Alat bukti Telegram", PROOF.exists(),
         "periksa telegram_proof.py"),
    ]
    return checks, cd_text, st


def cmd_health():
    checks, cd_text, st = health()
    print("Pemeriksa kesehatan pr.social —",
          datetime.now(WIB).strftime("%d %b %Y %H:%M WIB"))
    for nama, ok, saran in checks:
        print(f"  [{'OK ' if ok else '!! '}] {nama}"
              + ("" if ok else f"  -> {saran}"))
    print(f"  Cooldown Instagram: {cd_text} "
          f"(batch maks {st.get('instagram_batch_max', 10)}/run)")
    gagal = [n for n, ok, _ in checks if not ok]
    print("Hasil:", "semua sehat" if not gagal
          else f"{len(gagal)} masalah: " + ", ".join(gagal))
    return 0 if not gagal else 1


def cmd_status():
    checks, cd_text, st = health()
    print("=== Status pr.social ===",
          datetime.now(WIB).strftime("%d %b %Y %H:%M WIB"))
    print(f"Saldo terakhir tercatat : ${st.get('saldo', 0):.4f}")
    print(f"My Tasks                : All {st.get('all', '?')}, "
          f"Paid {st.get('paid', '?')}, "
          f"On review {st.get('on_review', '?')} "
          f"(${st.get('on_review_usd', 0):.4f}), "
          f"Rejected {st.get('rejected', '?')}")
    print(f"Cooldown Instagram      : {cd_text} "
          f"(batch maks {st.get('instagram_batch_max', 10)}/run)")
    slot = st.get("slot_habis", {})
    if slot:
        print("Slot habis tercatat     :",
              ", ".join(f"{k} {v}" for k, v in slot.items()))
    print("Kesehatan alat          :")
    for nama, ok, saran in checks:
        print(f"  [{'OK ' if ok else '!! '}] {nama}"
              + ("" if ok else f"  -> {saran}"))
    print("Run otomatis            : tiap 2 jam di cloud browser "
          "(Premium > TikTok > Instagram > X > Telegram), "
          "follow/like/join gratis saja")
    print("Masalah dikenal         : toolkit.py masalah  |  "
          "detail: toolkit.py masalah <id>")
    return 0


def load_masalah():
    return json.loads(MASALAH.read_text())


def cmd_masalah(args):
    data = load_masalah()
    if not args:
        print("Masalah pr.social yang dikenal + solusinya:")
        for mid, m in data.items():
            print(f"  {mid:28s} {m['nama']}")
        print("Detail satu masalah: toolkit.py masalah <id>")
        return 0
    m = data.get(args[0])
    if not m:
        print("Tidak dikenal. Pilihan:", ", ".join(data))
        return 2
    print(m["nama"])
    print("Gejala :", m["gejala"])
    print("Sebab  :", m["sebab"])
    print("Langkah perbaikan sah:")
    for i, langkah in enumerate(m["langkah_sah"], 1):
        print(f"  {i}. {langkah}")
    print("Butuh tangan user:", m["butuh_tangan_user"])
    return 0


def cmd_catat(args):
    """catat <id-masalah> <catatan...> -> log kejadian bertanggal."""
    if len(args) < 2:
        print("Pakai: toolkit.py catat <id-masalah> <catatan>")
        return 2
    data = load_masalah()
    if args[0] not in data:
        print("Id tidak dikenal. Pilihan:", ", ".join(data))
        return 2
    LOG.parent.mkdir(parents=True, exist_ok=True)
    entry = {"at": datetime.now(WIB).isoformat(timespec="seconds"),
             "masalah": args[0], "catatan": " ".join(args[1:])}
    with LOG.open("a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print("Tercatat:", entry["at"], entry["masalah"], "-", entry["catatan"])
    return 0


def cmd_fix_relay():
    if relay_http_ok():
        print("Relay sudah hidup dan tembus internet; tidak diubah.")
        return 0
    if not RELAY_SCRIPT.exists():
        print("Script relay tidak ditemukan:", RELAY_SCRIPT)
        return 1
    log = ROOT / "state" / "relay.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("ab") as lf:
        subprocess.Popen([sys.executable, str(RELAY_SCRIPT)],
                         stdout=lf, stderr=lf, start_new_session=True)
    for _ in range(20):
        time.sleep(0.5)
        if relay_port_open():
            break
    ok = relay_http_ok()
    print("Relay dinyalakan ulang; port 8888:",
          "terbuka" if relay_port_open() else "MASIH TERTUTUP",
          "| uji example.com lewat relay:", "200 OK" if ok else "GAGAL")
    return 0 if ok else 1


def passthrough(script, args):
    return subprocess.run([sys.executable, str(script), *args]).returncode


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "status"
    args = argv[2:]
    if cmd == "status":
        return cmd_status()
    if cmd == "health":
        return cmd_health()
    if cmd == "masalah":
        return cmd_masalah(args)
    if cmd == "catat":
        return cmd_catat(args)
    if cmd == "fix-relay":
        return cmd_fix_relay()
    if cmd in ("plan", "record", "state", "template"):
        return passthrough(FAST, [cmd, *args])
    if cmd == "sesi":
        # Penjaga sesi login + pemulihan (prsocial-session-guard).
        return passthrough(TOOLS / "prsocial-session-guard" / "guard.py", args)
    if cmd == "bukti":
        # Bukti Telegram asli; argumen diteruskan apa adanya.
        return passthrough(PROOF, args)
    print(__doc__)
    print("Perintah: status | health | masalah [id] | catat <id> <catatan> |")
    print("          fix-relay | plan/record/state/template (prsocial-fast) |")
    print("          bukti <username> [--join|--start-bot] (telegram_proof)")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
