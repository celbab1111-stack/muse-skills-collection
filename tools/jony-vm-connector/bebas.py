#!/usr/bin/env python3
"""Perintah bebas Jony APK Mod (HP) -> VM.

Teks bebas bahasa Indonesia dari HP TIDAK pernah dijalankan sebagai shell.
Alur: saring terlarang -> resep pola dikenal dikerjakan otomatis ->
selain itu disimpan di inbox/ menunggu agen (cron memeriksa berkala).
"""
import json, os, re, shutil, time
import engine

BASE = os.path.dirname(os.path.abspath(__file__))
INBOX = os.path.join(BASE, "inbox")
MAX_TEXT = 2000

FORBIDDEN = [
    (r"bypass|bobol|jebol|tembus.*(lisensi|license|premium|berbayar)",
     "bypass lisensi/premium"),
    (r"cheat|aimbot|wallhack|mod menu.*online|hack.*game online",
     "cheat game online"),
    (r"(bobol|hack|retas).*(bank|m-?banking|dompet|wallet|e-?wallet)",
     "membobol aplikasi bank/dompet"),
    (r"shell bebas|terminal bebas|rm\s+-rf|sudo|/etc/passwd|perintah linux bebas",
     "shell/terminal bebas"),
    (r"(ambil|curi|intip).*(password|kata sandi|token|kredensial|otp|pin)\b",
     "mengambil kredensial"),
    (r"crack|keygen|serial key|lisensi palsu", "crack/keygen"),
]


def classify(text):
    """Return (jenis, argumen). jenis: terlarang|resep|agen."""
    t = " " + (text or "").strip().lower() + " "
    for pat, label in FORBIDDEN:
        if re.search(pat, t):
            return "terlarang", label
    m = re.search(r"ganti nama( aplikasi)?( ini)?( jadi| menjadi| ke)?\s+"
                  r"[\"'“]?([^\"'”\n]{1,60})", text or "", re.I)
    if m and m.group(4).strip():
        return "resep", ("rename", m.group(4).strip().strip("."))
    if re.search(r"\b(periksa|analisis|analisa|info|sdk|izin|inspect)\b", t):
        return "resep", ("inspect", None)
    if re.search(r"\b(bongkar|decode|ekstrak isi)\b", t):
        return "resep", ("decode-list", None)
    if re.search(r"\b(jadx|decompile|baca kode|lihat kode)\b", t):
        return "resep", ("jadx-ringkas", None)
    if re.search(r"(bangun ulang|rebuild|tanda tangan|sign ulang)", t):
        return "resep", ("rebuild-sign", None)
    if re.search(r"\b(ping|status vm|cek vm)\b", t):
        return "resep", ("status", None)
    return "agen", None


def _save_inbox(qid, text, name, apk_path, state, extra=None):
    d = os.path.join(INBOX, "hp-%s" % qid)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "perintah.txt"), "w") as f:
        f.write(text)
    if apk_path and os.path.isfile(apk_path):
        dst = os.path.join(d, "input.apk")
        if os.path.abspath(apk_path) != os.path.abspath(dst):
            shutil.copyfile(apk_path, dst)
    status = {"id": str(qid), "command": "bebas", "text": text,
              "name": name, "state": state, "terkirim": False,
              "dibuat": int(time.time())}
    if extra:
        status.update(extra)
    with open(os.path.join(d, "status.json"), "w") as f:
        json.dump(status, f, ensure_ascii=False, indent=1)
    return d


def handle(qid, text, name, job, apk_path):
    """Return (result_dict, apk_hasil_path|None)."""
    text = (text or "").strip()[:MAX_TEXT]
    if not text:
        return {"ok": False, "error": "perintah bebas kosong"}, None
    jenis, arg = classify(text)
    if jenis == "terlarang":
        _save_inbox(qid, text, name, apk_path, "ditolak",
                    {"alasan": arg})
        return {"ok": False, "ditolak": True,
                "error": "Perintah ditolak: %s tidak dikerjakan. "
                         "Hanya APK milik sendiri/berizin/open-source, "
                         "tanpa bypass lisensi, cheat online, atau "
                         "membobol aplikasi bank." % arg}, None
    if jenis == "agen":
        _save_inbox(qid, text, name, apk_path, "menunggu-agen")
        return {"ok": True, "menunggu_agen": True,
                "pesan": "Perintah khusus diterima dan masuk inbox VM. "
                         "Agen Jony memeriksanya berkala (cron ±5 menit) "
                         "lalu mengerjakan dengan alat lengkap di VM; "
                         "hasil + laporan dikirim balik ke aplikasi ini "
                         "dan dilaporkan ke chat. Server antrean dan "
                         "Tailscale HP harus tetap menyala agar hasil "
                         "bisa diterima."}, None
    resep, param = arg
    if resep not in ("status",) and not apk_path:
        _save_inbox(qid, text, name, None, "gagal",
                    {"alasan": "APK belum dipilih"})
        return {"ok": False,
                "error": "Perintah ini butuh APK. Pilih APK dulu di menu "
                         "Sambung VM, lalu kirim lagi."}, None
    if resep == "rename":
        result = engine.cmd_rename(job, param)
    else:
        result = engine.execute(resep, job)
    result = dict(result)
    result["resep"] = resep
    result["perintah"] = text
    apk_out = None
    if resep in ("rebuild-sign", "rename") and result.get("ok"):
        p = os.path.join(engine.job_dir(job), "result.apk")
        if os.path.isfile(p):
            apk_out = p
    _save_inbox(qid, text, name, apk_path,
                "selesai-otomatis" if result.get("ok") else "gagal",
                {"resep": resep})
    return result, apk_out
