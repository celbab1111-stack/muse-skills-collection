#!/usr/bin/env python3
"""Pengambil antrean HP -> VM (jalur nyata).

VM tidak bisa menerima koneksi masuk dari tailnet, jadi arahnya dibalik:
aplikasi Jony APK Mod di HP membuka server antrean port 8766, dan VM
mengambil perintah keluar lewat tunnel proxy CONNECT :3130 (arah VM->HP
sudah terbukti pada Jony Game Controller). Perintah yang diambil tetap
hanya daftar putih engine.WHITELIST; hasil dikirim balik ke HP.
"""
import json, os, sys, time, urllib.request, urllib.error
import engine, bebas
from server import TOKEN, log

BASE = os.path.dirname(os.path.abspath(__file__))
PHONE_FILE = os.path.join(BASE, "phone.txt")  # isi: IP:port HP, mis 100.x:8766


def phone_base():
    if os.path.exists(PHONE_FILE):
        v = open(PHONE_FILE).read().strip()
        if v:
            return "http://" + v
    return "http://100.108.173.4:8766"


def opener():
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or ""
    if proxy:
        tunnel = proxy.rsplit(":", 1)[0] + ":3130"
        return urllib.request.build_opener(
            urllib.request.ProxyHandler({"http": tunnel, "https": tunnel}))
    return urllib.request.build_opener()


def req(method, path, data=None, ctype=None, timeout=60):
    r = urllib.request.Request(phone_base() + path, data=data, method=method)
    r.add_header("X-Jony-Token", TOKEN)
    if ctype:
        r.add_header("Content-Type", ctype)
    return opener().open(r, timeout=timeout)


def poll_once():
    try:
        with req("GET", "/queue", timeout=30) as resp:
            if resp.status == 204:
                return "antrean kosong"
            item = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return "HP menolak: HTTP %d" % e.code
    except Exception as e:
        return "HP tidak terjangkau: %s" % str(e)[:160]
    cmd, qid = item.get("command", ""), str(item.get("id", ""))
    name = engine.sanitize_name(item.get("name", "aplikasi.apk"))
    if cmd == "bebas":
        return _poll_bebas(qid, item, name)
    if cmd not in engine.WHITELIST:
        log("poller menolak perintah di luar daftar putih: %s" % cmd[:40])
        _post_result(qid, "teks", json.dumps(
            {"ok": False, "error": "perintah tidak ada di daftar putih"}).encode())
        return "ditolak: %s" % cmd
    job = "hp-%06d" % int(qid) if qid.isdigit() else "hp-invalid"
    d = engine.job_dir(job)
    os.makedirs(d, exist_ok=True)
    if cmd not in ("ping", "status"):
        with req("GET", "/apk?id=" + qid, timeout=300) as resp:
            data = resp.read(engine.MAX_APK + 1)
        if len(data) > engine.MAX_APK:
            _post_result(qid, "teks", json.dumps(
                {"ok": False, "error": "APK lebih dari 300 MB"}).encode())
            return "APK terlalu besar"
        with open(os.path.join(d, "input.apk"), "wb") as f:
            f.write(data)
        log("poller ambil perintah=%s nama=%s ukuran=%d" % (cmd, name, len(data)))
    result = engine.execute(cmd, job)
    _post_result(qid, "teks", json.dumps(result).encode())
    if cmd == "rebuild-sign" and result.get("ok"):
        apk = open(os.path.join(d, "result.apk"), "rb").read()
        _post_result(qid, "apk", apk)
    log("poller selesai perintah=%s ok=%s" % (cmd, result.get("ok")))
    return "selesai %s ok=%s" % (cmd, result.get("ok"))


def _poll_bebas(qid, item, name):
    text = str(item.get("text", ""))[:bebas.MAX_TEXT]
    job = "hp-%06d" % int(qid) if qid.isdigit() else "hp-invalid"
    d = engine.job_dir(job)
    os.makedirs(d, exist_ok=True)
    apk_path = None
    try:
        with req("GET", "/apk?id=" + qid, timeout=300) as resp:
            data = resp.read(engine.MAX_APK + 1)
        if len(data) > engine.MAX_APK:
            _post_result(qid, "teks", json.dumps(
                {"ok": False, "error": "APK lebih dari 300 MB"}).encode())
            return "bebas: APK terlalu besar"
        if data:
            apk_path = os.path.join(d, "input.apk")
            with open(apk_path, "wb") as f:
                f.write(data)
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
    result, apk_out = bebas.handle(qid, text, name, job, apk_path)
    _post_result(qid, "teks", json.dumps(result).encode())
    if apk_out:
        _post_result(qid, "apk", open(apk_out, "rb").read())
    log("poller bebas id=%s ok=%s menunggu_agen=%s" % (
        qid, result.get("ok"), result.get("menunggu_agen", False)))
    return "bebas selesai ok=%s" % result.get("ok")


def deliver_done():
    """Kirim hasil pekerjaan agen (inbox state=selesai) balik ke HP."""
    sent = 0
    if not os.path.isdir(bebas.INBOX):
        return sent
    for entry in sorted(os.listdir(bebas.INBOX)):
        sp = os.path.join(bebas.INBOX, entry, "status.json")
        if not os.path.isfile(sp):
            continue
        try:
            st = json.load(open(sp))
        except Exception:
            continue
        if st.get("state") != "selesai" or st.get("terkirim"):
            continue
        qid = str(st.get("id", ""))
        laporan = st.get("laporan") or "Pekerjaan selesai."
        try:
            _post_result(qid, "teks", json.dumps(
                {"ok": True, "dari_agen": True,
                 "pesan": laporan}).encode())
            rp = os.path.join(bebas.INBOX, entry, "result.apk")
            if os.path.isfile(rp):
                _post_result(qid, "apk", open(rp, "rb").read())
            st["terkirim"] = True
            with open(sp, "w") as f:
                json.dump(st, f, ensure_ascii=False, indent=1)
            sent += 1
            log("poller kirim hasil agen id=%s" % qid)
        except Exception as e:
            log("poller gagal kirim hasil agen id=%s: %s"
                % (qid, str(e)[:120]))
    return sent


def _post_result(qid, jenis, data):
    try:
        req("POST", "/hasil?id=%s&jenis=%s" % (qid, jenis), data=data,
            ctype="application/octet-stream", timeout=300).read()
    except Exception as e:
        log("poller gagal kirim hasil: %s" % str(e)[:160])


if __name__ == "__main__":
    if "--loop" in sys.argv:
        while True:
            deliver_done()
            print(poll_once(), flush=True)
            time.sleep(10)
    else:
        print(poll_once())
