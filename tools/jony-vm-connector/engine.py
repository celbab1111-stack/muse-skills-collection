#!/usr/bin/env python3
"""Mesin perintah daftar-putih Jony APK Mod <-> VM.
Hanya perintah tetap di bawah yang boleh jalan. Tidak ada shell bebas.
Alat lengkap tetap di VM: apktool, jadx, aapt2, zipalign, apksigner.
"""
import os, re, shlex, subprocess, zipfile, hashlib, json, time

BASE = os.path.dirname(os.path.abspath(__file__))
JOBS = os.path.join(BASE, "jobs")
KEYSTORE = os.path.join(BASE, "debug.keystore")
WHITELIST = ("ping", "status", "inspect", "decode-list", "jadx-ringkas",
             "rebuild-sign")
MAX_APK = 300 * 1024 * 1024


def sanitize_name(name):
    name = os.path.basename(name or "aplikasi.apk")
    name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    if not name.lower().endswith(".apk"):
        name += ".apk"
    return name[:120] or "aplikasi.apk"


def job_dir(job_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]{6,40}", job_id or ""):
        raise ValueError("id pekerjaan tidak valid")
    return os.path.join(JOBS, job_id)


def run_tool(args, timeout=600):
    """Jalankan alat toolkit dengan env.sh; args daftar tetap, bukan shell bebas."""
    cmd = "source ~/workspace/tools/apk-toolkit/env.sh >/dev/null 2>&1; " + \
        " ".join(shlex.quote(a) for a in args)
    p = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True,
                       timeout=timeout)
    out = (p.stdout or "") + (p.stderr or "")
    out = "\n".join(l for l in out.splitlines()
                    if "Picked up JDK_JAVA_OPTIONS" not in l)
    return p.returncode, out.strip()


def ensure_keystore():
    if not os.path.exists(KEYSTORE):
        run_tool(["keytool", "-genkeypair", "-keystore", KEYSTORE,
                  "-storepass", "android", "-keypass", "android",
                  "-alias", "debug", "-keyalg", "RSA", "-keysize", "2048",
                  "-validity", "10000",
                  "-dname", "CN=Debug, OU=Jony VM Connector, O=Debug, "
                            "L=Jakarta, ST=Jakarta, C=ID"], timeout=120)


def cmd_ping(job):
    return {"ok": True, "pesan": "VM Jony siap", "waktu": int(time.time())}


def cmd_status(job):
    _, apktool = run_tool(["apktool", "--version"], timeout=60)
    _, jadx = run_tool(["jadx", "--version"], timeout=60)
    jobs = sorted(os.listdir(JOBS)) if os.path.isdir(JOBS) else []
    return {"ok": True, "apktool": apktool.splitlines()[-1] if apktool else "?",
            "jadx": jadx.splitlines()[-1] if jadx else "?",
            "jumlah_pekerjaan": len(jobs),
            "perintah_diizinkan": list(WHITELIST)}


def _input_apk(job):
    d = job_dir(job)
    p = os.path.join(d, "input.apk")
    if not os.path.isfile(p):
        raise FileNotFoundError("APK belum diunggah untuk pekerjaan ini")
    return d, p


def cmd_inspect(job):
    d, apk = _input_apk(job)
    rc, badging = run_tool(["aapt2", "dump", "badging", apk], timeout=120)
    info = {"ok": rc == 0, "ukuran_byte": os.path.getsize(apk),
            "sha256": hashlib.sha256(open(apk, "rb").read()).hexdigest()}
    for line in badging.splitlines():
        m = re.match(r"package: name='([^']+)' versionCode='([^']*)' "
                     r"versionName='([^']*)'", line)
        if m:
            info.update(package=m.group(1), versionCode=m.group(2),
                        versionName=m.group(3))
        m = re.match(r"application-label:'([^']*)'", line)
        if m:
            info["label"] = m.group(1)
        m = re.match(r"sdkVersion:'([^']*)'", line)
        if m:
            info["minSdk"] = m.group(1)
        m = re.match(r"targetSdkVersion:'([^']*)'", line)
        if m:
            info["targetSdk"] = m.group(1)
    info["izin"] = re.findall(r"uses-permission: name='([^']+)'", badging)
    try:
        with zipfile.ZipFile(apk) as z:
            names = z.namelist()
        info["jumlah_file_dalam_apk"] = len(names)
        info["dex"] = [n for n in names if re.fullmatch(r"classes\d*\.dex", n)]
        info["native_lib"] = [n for n in names if n.startswith("lib/")][:20]
    except Exception as e:
        info["zip_error"] = str(e)
    # androguard ringkas (boleh gagal, tidak menggagalkan inspect)
    try:
        rc2, ag = run_tool(["androguard", "apkid", apk], timeout=180)
        info["androguard_ok"] = rc2 == 0
        info["androguard_ringkas"] = "\n".join(ag.splitlines()[:15])
    except Exception as e:
        info["androguard_ok"] = False
        info["androguard_ringkas"] = str(e)[:200]
    return info


def _decode(job):
    d, apk = _input_apk(job)
    decoded = os.path.join(d, "decoded")
    rc, out = run_tool(["apktool", "d", "-f", apk, "-o", decoded], timeout=900)
    return d, decoded, rc, out


def cmd_decode_list(job):
    d, decoded, rc, out = _decode(job)
    files = []
    for root, _, fs in os.walk(decoded):
        for f in fs:
            files.append(os.path.relpath(os.path.join(root, f), decoded))
    return {"ok": rc == 0, "jumlah_file_hasil_bongkar": len(files),
            "contoh_file": sorted(files)[:60],
            "log_terakhir": "\n".join(out.splitlines()[-8:])}


def cmd_jadx(job):
    d, apk = _input_apk(job)
    outdir = os.path.join(d, "jadx")
    rc, out = run_tool(["jadx", "--no-res", "-d", outdir, apk], timeout=900)
    java = []
    for root, _, fs in os.walk(outdir):
        for f in fs:
            if f.endswith(".java"):
                java.append(os.path.relpath(os.path.join(root, f), outdir))
    pkgs = sorted(set("/".join(p.split("/")[:3]) for p in java))[:40]
    return {"ok": rc == 0 or bool(java), "jumlah_file_java": len(java),
            "paket_teratas": pkgs,
            "log_terakhir": "\n".join(out.splitlines()[-8:])}


def cmd_rebuild_sign(job):
    d, apk = _input_apk(job)
    decoded = os.path.join(d, "decoded")
    if not os.path.isdir(decoded):
        _, _, rc, out = _decode(job)
        if rc != 0:
            return {"ok": False, "tahap": "decode",
                    "log_terakhir": "\n".join(out.splitlines()[-15:])}
    ensure_keystore()
    unsigned = os.path.join(d, "rebuilt-unsigned.apk")
    aligned = os.path.join(d, "rebuilt-aligned.apk")
    result = os.path.join(d, "result.apk")
    rc, out = run_tool(["apktool", "b", decoded, "-o", unsigned], timeout=900)
    if rc != 0:
        return {"ok": False, "tahap": "rebuild",
                "log_terakhir": "\n".join(out.splitlines()[-15:])}
    rc, out = run_tool(["zipalign", "-f", "-p", "4", unsigned, aligned],
                       timeout=300)
    if rc != 0:
        return {"ok": False, "tahap": "zipalign", "log_terakhir": out[-800:]}
    rc, out = run_tool(["apksigner", "sign", "--ks", KEYSTORE,
                        "--ks-pass", "pass:android", "--key-pass",
                        "pass:android", "--out", result, aligned], timeout=300)
    if rc != 0:
        return {"ok": False, "tahap": "sign", "log_terakhir": out[-800:]}
    rc, out = run_tool(["apksigner", "verify", "--verbose", result],
                       timeout=300)
    verified = rc == 0 and "Verified" in out
    return {"ok": verified, "tahap": "selesai", "terverifikasi": verified,
            "ukuran_hasil_byte": os.path.getsize(result) if verified else 0,
            "catatan": "Tanda tangan berubah dari aslinya; uninstall versi "
                       "lama dulu sebelum memasang hasil ini."}


COMMANDS = {"ping": cmd_ping, "status": cmd_status, "inspect": cmd_inspect,
            "decode-list": cmd_decode_list, "jadx-ringkas": cmd_jadx,
            "rebuild-sign": cmd_rebuild_sign}


def execute(command, job):
    if command not in COMMANDS:
        return {"ok": False, "error": "perintah tidak ada di daftar putih",
                "perintah_diizinkan": list(WHITELIST)}
    try:
        return COMMANDS[command](job)
    except Exception as e:
        return {"ok": False, "error": str(e)[:500]}


def _rebuild_pipeline(d, decoded):
    ensure_keystore()
    unsigned = os.path.join(d, "rebuilt-unsigned.apk")
    aligned = os.path.join(d, "rebuilt-aligned.apk")
    result = os.path.join(d, "result.apk")
    rc, out = run_tool(["apktool", "b", decoded, "-o", unsigned], timeout=900)
    if rc != 0:
        return {"ok": False, "tahap": "rebuild",
                "log_terakhir": "\n".join(out.splitlines()[-15:])}
    rc, out = run_tool(["zipalign", "-f", "-p", "4", unsigned, aligned],
                       timeout=300)
    if rc != 0:
        return {"ok": False, "tahap": "zipalign", "log_terakhir": out[-800:]}
    rc, out = run_tool(["apksigner", "sign", "--ks", KEYSTORE,
                        "--ks-pass", "pass:android", "--key-pass",
                        "pass:android", "--out", result, aligned], timeout=300)
    if rc != 0:
        return {"ok": False, "tahap": "sign", "log_terakhir": out[-800:]}
    rc, out = run_tool(["apksigner", "verify", "--verbose", result],
                       timeout=300)
    verified = rc == 0 and "Verified" in out
    return {"ok": verified, "tahap": "selesai", "terverifikasi": verified,
            "ukuran_hasil_byte": os.path.getsize(result) if verified else 0,
            "catatan": "Tanda tangan berubah dari aslinya; uninstall versi "
                       "lama dulu sebelum memasang hasil ini."}


def cmd_rename(job, new_name):
    """Ganti nama aplikasi: decode -> ubah label -> rebuild+sign+verify."""
    import xml.etree.ElementTree as ET
    d, apk = _input_apk(job)
    _, decoded, rc, out = _decode(job)
    if rc != 0:
        return {"ok": False, "tahap": "decode",
                "log_terakhir": "\n".join(out.splitlines()[-15:])}
    changed = []
    # 1) res/values/strings.xml app_name
    for root, _, fs in os.walk(os.path.join(decoded, "res")):
        if "strings.xml" in fs:
            p = os.path.join(root, "strings.xml")
            s = open(p, encoding="utf-8", errors="ignore").read()
            s2, n = re.subn(r'(<string name="app_name"[^>]*>)[^<]*(</string>)',
                            lambda m: m.group(1) + _xml_escape(new_name)
                            + m.group(2), s, count=1)
            if n:
                open(p, "w", encoding="utf-8").write(s2)
                changed.append(os.path.relpath(p, decoded))
    # 2) AndroidManifest android:label literal (bukan @string/...)
    mp = os.path.join(decoded, "AndroidManifest.xml")
    if os.path.isfile(mp):
        s = open(mp, encoding="utf-8", errors="ignore").read()
        s2, n = re.subn(r'android:label="(?!@)[^"]*"',
                        'android:label="%s"' % _xml_escape(new_name),
                        s, count=1)
        if n:
            open(mp, "w", encoding="utf-8").write(s2)
            changed.append("AndroidManifest.xml")
    if not changed:
        return {"ok": False, "tahap": "ganti-nama",
                "error": "label aplikasi tidak ditemukan untuk diganti"}
    result = _rebuild_pipeline(d, decoded)
    result["nama_baru"] = new_name
    result["file_diubah"] = changed
    if result.get("ok"):
        _, badging = run_tool(
            ["aapt2", "dump", "badging", os.path.join(d, "result.apk")],
            timeout=120)
        m = re.search(r"application-label:'([^']*)'", badging)
        result["label_hasil"] = m.group(1) if m else "?"
    return result


def _xml_escape(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;").replace('"', "&quot;"))
