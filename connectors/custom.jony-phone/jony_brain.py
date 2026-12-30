#!/usr/bin/env python3
"""Otak Muse tersambung live ke HP: loop cepat amati->putuskan->bertindak.
Siklus memakai protokol debugging jony-debug/1 (DOM.getDocument +
Runtime.evaluateDecision untuk melihat, Input.* terverifikasi untuk
bertindak, Page screencast ack), fallback endpoint lama bila APK
belum v5.2.
Tanpa jeda chat. Keputusan memakai alat inspeksi + chip otak gamer
(jony_inspect.decide_next + gamer_brain): popup peti BUKA = pintu iklan
berhadiah, gerakan gameplay sesuai mekanik genre (ketuk tengah untuk
lempar pisau, sapuan tengah untuk potong, dst), bukan sapuan membabi
buta. Aturan aman: tombol berisiko (Tukar/withdraw, beli/bayar, wallet,
login, Install/Download/Play Now) tidak pernah diketuk, reward hanya
dari saldo berubah. Token lewat --token/env, tidak disimpan."""
import argparse, json, os, socket, sys, time
from urllib.parse import urlparse

import gamer_brain
import jony_inspect

RISKY = ("beli", "bayar", "top up", "topup", "deposit", "withdraw",
         "tarik dana", "wallet", "connect wallet", "install", "instal",
         "download", "unduh", "sign", "approve", "login", "masuk akun",
         "play now", "main sekarang", "harga", "rp", "$")
CLOSE = ("✕", "×", "x", "tutup", "close", "continue", "lanjut",
         "tidak, terima kasih", "no thanks", "nanti saja", "maybe later",
         "selesai", "done", "skip", "lewati")
CLAIM = ("klaim", "claim", "ambil hadiah", "collect", "terima hadiah",
         "hadiah gratis", "free reward")
WATCH = ("tonton iklan", "watch ad", "tonton video", "watch video",
         "iklan gratis", "free ad", "lihat iklan", "putar iklan")

class Phone:
    def __init__(self, token):
        self.token = token
        proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or ""
        self.tunnel = (os.environ.get("JONY_TUNNEL_HOST")
                       or urlparse(proxy).hostname or "127.0.0.1", 3130)
        self.host = os.environ.get("JONY_PHONE_HOST", "100.108.173.4")
        self.port = int(os.environ.get("JONY_PHONE_PORT", "8765"))

    def request(self, method, path, body=""):
        s = socket.create_connection(self.tunnel, timeout=10)
        s.sendall(f"CONNECT {self.host}:{self.port} HTTP/1.1\r\n"
                  f"Host: {self.host}:{self.port}\r\n\r\n".encode())
        resp = b""
        while b"\r\n\r\n" not in resp:
            chunk = s.recv(4096)
            if not chunk:
                raise ConnectionError("tunnel menolak")
            resp += chunk
        if b" 200" not in resp.split(b"\r\n")[0]:
            raise ConnectionError("tunnel: " + resp.split(b"\r\n")[0].decode(errors="ignore"))
        data = body.encode()
        s.sendall(f"{method} {path} HTTP/1.1\r\nHost: {self.host}\r\n"
                  f"X-Jony-Token: {self.token}\r\n"
                  f"Content-Length: {len(data)}\r\nConnection: close\r\n\r\n".encode() + data)
        out = b""
        while True:
            chunk = s.recv(65536)
            if not chunk:
                break
            out += chunk
        s.close()
        return out.split(b"\r\n\r\n", 1)[1].decode(errors="ignore")

    def get(self, path):
        return json.loads(self.request("GET", path))

    def cmd(self, c):
        return json.loads(self.request("POST", "/command", c))

    def debug(self, domain, method, params=None):
        """Satu panggilan protokol debugging; hasil result-nya."""
        body = json.dumps(params or {})
        r = json.loads(self.request(
            "POST", f"/debug/{domain}/{method}", body))
        if not r.get("ok"):
            raise ConnectionError(
                f"debug {domain}.{method}: {r.get('error')}")
        return r.get("result") or {}

    def screen_debug(self):
        """Layar via DOM + Runtime; None bila protokol belum ada."""
        try:
            dom = self.debug("DOM", "getDocument")
            dec = self.debug("Runtime", "evaluateDecision")
        except Exception:
            return None
        return dom_to_screen(dom, dec)

    def cmd_debug(self, c):
        """Perintah lewat Input/Target/Page terverifikasi; fallback
        /command untuk perintah di luar peta protokol."""
        mapped = command_to_debug(c)
        if mapped is None:
            return self.cmd(c)
        domain, method, params = mapped
        try:
            return self.debug(domain, method, params)
        except ConnectionError:
            return self.cmd(c)


def dom_to_screen(dom, dec):
    """Snapshot DOM + keputusan Runtime -> format layar lama yang
    dipakai decide_action (items label/x/y + package + state).
    Node terlarang tetap dibawa sebagai info; decide_action dan
    protokol sama-sama menolak mengetuknya."""
    items = []
    for n in dom.get("nodes", []):
        label = (n.get("text") or n.get("description") or "").strip()
        if not label:
            continue
        center = n.get("center") or {}
        items.append({"label": label, "x": center.get("x", 0),
                      "y": center.get("y", 0),
                      "role": n.get("role", ""),
                      "safety": n.get("safety", ""),
                      "nodeId": n.get("nodeId")})
    return {"package": dec.get("package") or dom.get("package", ""),
            "state": dec.get("state") or dom.get("state", ""),
            "balance": dec.get("balance", -1),
            "decision": dec.get("decision", ""),
            "items": items}


def command_to_debug(c):
    """Perintah connector lama -> (domain, method, params) protokol.
    None = tidak ada padanan, pakai /command."""
    c = (c or "").strip()
    if c.startswith("tap:"):
        x, _, y = c[4:].partition(",")
        return ("Input", "dispatchTap", {"x": int(x), "y": int(y)})
    if c.startswith("doubletap:"):
        x, _, y = c[10:].partition(",")
        return ("Input", "dispatchDoubleTap", {"x": int(x), "y": int(y)})
    if c.startswith("longpress:"):
        f = c[10:].split(",")
        return ("Input", "dispatchLongPress",
                {"x": int(f[0]), "y": int(f[1]),
                 "durationMs": int(f[2]) if len(f) > 2 else 700})
    if c.startswith("swipe:") or c.startswith("drag:"):
        method = "dispatchSwipe" if c.startswith("swipe:") else "dispatchDrag"
        f = c.split(":", 1)[1].split(",")
        return ("Input", method,
                {"x1": int(f[0]), "y1": int(f[1]), "x2": int(f[2]),
                 "y2": int(f[3]),
                 "durationMs": int(f[4]) if len(f) > 4 else 300})
    if c.startswith("open:"):
        return ("Target", "activateTarget", {"package": c[5:]})
    if c in ("back", "home"):
        return ("Page", "navigate", {"action": c})
    if c == "wake":
        return ("Emulation", "setWake", {})
    if c.startswith("taptext:"):
        return ("Input", "tapText", {"text": c[8:]})
    if c.startswith("type:"):
        return ("Input", "insertText", {"text": c[5:]})
    return None


def find(items, phrases, exact=False):
    best = None
    for i in items:
        label = (i.get("label") or "").strip().lower()
        if not label or any(r in label for r in RISKY):
            continue
        hit = label in phrases if exact else any(p in label for p in phrases)
        if hit and (best is None or len(label) < len(best["label"])):
            best = i
    return best

def load_profile(game):
    """Profil hasil inspeksi (termasuk chip_gamer) bila ada; bila belum,
    profil minimal — chip tetap bisa mendeteksi mekanik dari layar."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "profiles", game + ".json")
    try:
        with open(path, encoding="utf-8") as f:
            profile = json.load(f)
        if profile.get("package") == game:
            return profile
    except (OSError, ValueError):
        pass
    return {"package": game}

def decide_action(profile, screen, game):
    """Satu keputusan loop otak dari layar sekarang.

    Mengembalikan (perintah_connector|None, keterangan, keputusan).
    Urutan: keputusan inspeksi/chip gamer (package asing, iklan
    berjalan, tutup/klaim/pintu iklan bernilai tinggi, lanjut, gerakan
    mekanik) -> cadangan frasa lama hanya untuk dismiss/klaim/tonton
    yang terklasifikasi aman -> gerakan mekanik chip saat gameplay.
    Tombol terlarang tidak pernah jadi perintah.
    """
    items = screen.get("items", [])
    pkg, state = screen.get("package", ""), screen.get("state", "")
    keputusan = jony_inspect.decide_next(profile, screen)
    if keputusan:
        aksi = keputusan["aksi"]
        if aksi == "tap":
            return (f"tap:{keputusan['x']},{keputusan['y']}",
                    f"{keputusan.get('peran')} '{keputusan.get('label')}'",
                    keputusan)
        if aksi == "gerakan":
            return (keputusan["perintah"],
                    f"main mekanik {keputusan.get('mekanik')}: "
                    f"{keputusan['perintah']}", keputusan)
        if aksi == "back":
            return ("back", keputusan["alasan"], keputusan)
        # tunggu/amati_lagi/berhenti_minta_user/back_lalu_buka_game
        # ditangani pemanggil; di sini bukan perintah ketuk
        return (None, f"{aksi}: {keputusan['alasan']}", keputusan)
    # cadangan: frasa lama, tetap disaring RISKY oleh find()
    close = find(items, ("tidak, terima kasih", "no thanks", "nanti saja"))
    claim = find(items, CLAIM)
    watch = find(items, WATCH)
    if close:
        return (f"tap:{close['x']},{close['y']}",
                f"tolak tawaran '{close['label']}'", {"aksi": "tap"})
    if claim and pkg == game:
        return (f"tap:{claim['x']},{claim['y']}",
                f"klaim '{claim['label']}'", {"aksi": "tap"})
    if watch and pkg == game:
        return (f"tap:{watch['x']},{watch['y']}",
                f"tonton iklan '{watch['label']}'", {"aksi": "tap"})
    if pkg == game and state in ("PLAYING", "GAME_MENU"):
        gerakan = gamer_brain.gesture_command(profile, screen)
        if gerakan:
            return (gerakan["perintah"],
                    f"main mekanik {gerakan.get('mekanik')}: "
                    f"{gerakan['perintah']}", gerakan)
    return (None, "amati", None)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--token", default=os.environ.get("JONY_PHONE_TOKEN", ""))
    ap.add_argument("--seconds", type=int, default=120)
    ap.add_argument("--game", default="com.fruit.slicerush")
    ap.add_argument("--interval", type=float, default=1.2)
    a = ap.parse_args()
    phone = Phone(a.token)
    stop_file = "/tmp/jony-brain-stop"
    if os.path.exists(stop_file):
        os.remove(stop_file)
    deadline = time.time() + a.seconds
    last_action, last_at = "", 0.0
    last_sig, stuck, recoveries = "", 0, 0
    profile = load_profile(a.game)
    chip = profile.get("chip_gamer") or {}
    print(f"[otak] tersambung, target {a.game}, {a.seconds} dtk, "
          f"mekanik chip: {chip.get('nama_mekanik', 'deteksi dari layar')}",
          flush=True)
    while time.time() < deadline and not os.path.exists(stop_file):
        t0 = time.time()
        try:
            sc = phone.screen_debug() or phone.get("/screen")
        except Exception as e:
            print(f"[otak] putus: {e}; coba lagi", flush=True)
            time.sleep(2); continue
        items = sc.get("items", [])
        pkg, state = sc.get("package", ""), sc.get("state", "")
        # Terlempar ke Play Store/web/app lain: buang, kembali ke game.
        foreign = pkg and pkg != a.game and not any(k in pkg for k in
            ("facebook", "gms", "unity3d", "applovin", "systemui",
             "jony.gamecontroller", "launcher", "inputmethod"))
        if foreign:
            try:
                print(f"[otak] terlempar ke {pkg} -> buang, kembali ke game",
                      flush=True)
                phone.cmd_debug("back"); time.sleep(1.5)
                sc2 = phone.screen_debug() or phone.get("/screen")
                if sc2.get("package") != a.game:
                    phone.cmd_debug("open:" + a.game)
                time.sleep(2)
            except Exception as e:
                print(f"[otak] kembali ke game gagal: {e}", flush=True)
            continue
        perintah, keterangan, keputusan = decide_action(profile, sc, a.game)
        if keputusan and keputusan.get("aksi") == "berhenti_minta_user":
            print(f"[otak] berhenti: {keterangan} (gerbang user)",
                  flush=True)
            break
        action = (perintah, keterangan) if perintah else None
        # gerakan mekanik boleh berulang tiap interval gerakan chip;
        # ketukan tombol tetap berjeda 6 dtk agar tidak dobel
        jeda_ulang = 6
        if keputusan and keputusan.get("aksi") == "gerakan":
            jeda_ulang = max(0.4, keputusan.get("interval_ms", 800) / 1000)
        # --- pemulihan otomatis: layar macet -> tangga perbaikan
        sig = pkg + "|" + state + "|" + ",".join(
            sorted((i.get("label") or "")[:20] for i in items[:12]))
        # gameplay aktif (gerakan mekanik jalan) bukan layar macet
        # walau labelnya sama; macet hanya bila tidak ada aksi berguna
        stuck = stuck + 1 if (sig == last_sig and not action) else 0
        last_sig = sig
        if stuck >= 8 and pkg != "com.jony.gamecontroller":
            recoveries += 1
            step = recoveries % 3
            try:
                if step == 1:
                    phone.cmd_debug("back"); print("[otak] macet -> Back", flush=True)
                elif step == 2:
                    phone.cmd_debug("open:" + a.game)
                    print("[otak] macet -> buka ulang game", flush=True)
                else:
                    try: phone.cmd_debug("wake")
                    except Exception: pass
                    phone.cmd_debug("home"); time.sleep(1)
                    phone.cmd_debug("open:" + a.game)
                    print("[otak] macet -> bangunkan+Home+buka game", flush=True)
            except Exception as e:
                print(f"[otak] pemulihan gagal: {e}", flush=True)
            stuck = 0
            time.sleep(2)
            continue
        ms = int((time.time() - t0) * 1000)
        if action and (action[0] != last_action
                       or time.time() - last_at > jeda_ulang):
            try:
                phone.cmd_debug(action[0])
                print(f"[otak] {state} {pkg} -> {action[1]} ({ms}ms)",
                      flush=True)
                last_action, last_at = action[0], time.time()
            except Exception as e:
                print(f"[otak] perintah gagal: {e}", flush=True)
        else:
            print(f"[otak] {state} {pkg} amati ({ms}ms)", flush=True)
        time.sleep(max(0.2, a.interval - (time.time() - t0)))
    print("[otak] selesai", flush=True)

if __name__ == "__main__":
    main()
