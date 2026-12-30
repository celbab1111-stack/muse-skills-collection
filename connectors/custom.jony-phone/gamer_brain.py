#!/usr/bin/env python3
"""Chip otak skills gamer untuk alat Jony (sisi VM).

Basis pengetahuannya di gamer_brain.json (genre/mekanik, strategi
progres, ekonomi iklan berhadiah, manajemen risiko, pembelajaran
adaptif, game yang dikenal). Modul ini yang membuat pengetahuan itu
bekerja: mendeteksi mekanik game dari bukti layar, memilih gerakan
yang tepat, menilai pintu iklan, menyusun rencana main/farming, dan
menyesuaikan strategi dari hasil ketukan/gerakan.

Dipakai:
- jony_inspect.py: profil game kini membawa `chip_gamer` (mekanik +
  gerakan + strategi + ekonomi iklan + risiko) dan laporan user
  menampilkannya; decide_next mengusulkan gerakan mekanik saat layar
  gameplay tidak punya tombol aman.
- jony_brain.py: loop otak memakai decide_next + gerakan mekanik dari
  chip ini, bukan sapuan membabi buta untuk semua game.

Pengaman tidak berubah: tombol terlarang (Tukar/withdraw, beli/bayar,
wallet, login, Install/Download/Play Now) tidak pernah diusulkan;
reward hanya terbukti dari saldo berubah.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
BRAIN_PATH = os.path.join(HERE, "gamer_brain.json")
_cache = None


def load_brain(path=BRAIN_PATH):
    """Muat basis pengetahuan gamer (di-cache; file JSON = sumbernya)."""
    global _cache
    if _cache is None or path != BRAIN_PATH:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if path == BRAIN_PATH:
            _cache = data
        return data
    return _cache


def _norm(label):
    return re.sub(r"\s+", " ", (label or "").strip().lower())


def genre_by_id(genre_id, brain=None):
    brain = brain or load_brain()
    for g in brain["genre"]:
        if g["id"] == genre_id:
            return g
    return None


def _labels_of(observations):
    """Semua label dari observasi analyze_screen ATAU layar /screen mentah."""
    labels = []
    for obs in observations or []:
        for k in obs.get("kandidat", []) or obs.get("items", []) or []:
            if k.get("label"):
                labels.append(k["label"])
    return labels


def detect_mechanic(observations, package="", brain=None):
    """Deteksi genre/mekanik inti dari bukti layar.

    Skor dari frasa penanda tiap genre di gabungan label; game yang
    dikenal (gamer_brain.json: game_dikenal) menang dengan keyakinan
    tinggi. Mengembalikan dict mekanik + gerakan + keyakinan + bukti,
    atau mekanik None bila bukti belum cukup (amati lagi, jangan tebak).
    """
    brain = brain or load_brain()
    dikenal = (brain.get("game_dikenal") or {}).get(package)
    if dikenal:
        genre = genre_by_id(dikenal["mekanik"], brain) or {}
        gerakan = dict(genre.get("gerakan", {}))
        gerakan.update(dikenal.get("gerakan", {}))
        return {"mekanik": dikenal["mekanik"],
                "nama": genre.get("nama", dikenal["mekanik"]),
                "keyakinan": 0.95,
                "bukti": [f"game dikenal: {dikenal.get('nama', package)} "
                          f"({package})"],
                "gerakan": gerakan,
                "strategi": genre.get("strategi", []),
                "risiko": genre.get("risiko", []),
                "catatan_game": dikenal.get("catatan", ""),
                "pintu_iklan_game": dikenal.get("pintu_iklan", "")}
    ctx = " | ".join(_norm(l) for l in _labels_of(observations))
    terbaik = None
    for genre in brain["genre"]:
        cocok = [p for p in genre["penanda"] if p in ctx]
        if not cocok:
            continue
        # frasa panjang/spesifik lebih berbobot daripada kata tunggal
        skor = sum(2 if " " in p else 1 for p in cocok)
        if terbaik is None or skor > terbaik[0]:
            terbaik = (skor, genre, cocok)
    if not terbaik:
        return {"mekanik": None, "nama": "belum terdeteksi",
                "keyakinan": 0.3,
                "bukti": ["tidak ada frasa penanda genre di layar teramati"],
                "gerakan": {}, "strategi": [], "risiko": []}
    skor, genre, cocok = terbaik
    keyakinan = min(0.92, 0.55 + 0.12 * skor)
    return {"mekanik": genre["id"], "nama": genre["nama"],
            "keyakinan": round(keyakinan, 2),
            "bukti": [f"frasa penanda cocok: {cocok}"],
            "gerakan": dict(genre["gerakan"]),
            "strategi": genre.get("strategi", []),
            "risiko": genre.get("risiko", [])}


# Pintu iklan: pola label -> (jenis pintu, prioritas dasar, catatan nilai)
PINTU_IKLAN = (
    ("peti", "peti_sesudah_level", 90),
    ("gandakan", "gandakan_hadiah_besar", 85),
    ("double", "gandakan_hadiah_besar", 85),
    ("2x", "gandakan_hadiah_besar", 85),
    ("hadiah harian", "hadiah_harian", 70),
    ("daily reward", "hadiah_harian", 70),
    ("tonton iklan", "tonton_iklan_koin_energi", 60),
    ("watch ad", "tonton_iklan_koin_energi", 60),
    ("watch video", "tonton_iklan_koin_energi", 60),
    ("tonton video", "tonton_iklan_koin_energi", 60),
    ("hidup kedua", "hidup_kedua_babak_besar", 50),
    ("revive", "hidup_kedua_babak_besar", 50),
    ("roda", "roda_keberuntungan", 30),
    ("spin", "roda_keberuntungan", 30),
    ("wheel", "roda_keberuntungan", 30),
)


def assess_reward_offer(label, context_labels=(), brain=None):
    """Nilai satu tawaran iklan berhadiah: jenis pintu + skor prioritas.

    BUKA pada konteks peti = pintu peti (prioritas tertinggi). Skor
    dipakai memilih pintu mana yang didahulukan; nilai hadiah yang
    terlihat angkanya menaikkan skor. Ini penilaian strategi, bukan
    izin mengetuk: keamanan tombol tetap diputuskan jony_inspect.
    """
    text = _norm(label)
    ctx = " | ".join(_norm(c) for c in context_labels)
    if text in ("buka", "open") and ("peti" in ctx or "chest" in ctx):
        jenis, skor = "peti_sesudah_level", 90
        alasan = ("BUKA popup peti = pintu iklan berhadiah sesudah level; "
                  "iklan tidak muncul sendiri tanpa ini")
    else:
        jenis, skor, alasan = "tidak_dikenal", 20, \
            "pola pintu iklan belum dikenal; nilai belum terbukti"
        for pola, j, s in PINTU_IKLAN:
            if pola in text:
                jenis, skor = j, s
                alasan = f"pola pintu iklan '{j}' dari label '{label}'"
                break
    if re.search(r"\d", text) or re.search(r"rp\s*\d", ctx):
        skor += 5
        alasan += "; nilai hadiah terlihat angkanya"
    return {"jenis_pintu": jenis, "skor_prioritas": skor, "alasan": alasan,
            "layak": skor >= 50}


def progression_advice(observations, brain=None):
    """Saran progres dari yang terlihat di layar (misi/energi/upgrade)."""
    brain = brain or load_brain()
    ctx = " | ".join(_norm(l) for l in _labels_of(observations))
    saran = []
    if any(p in ctx for p in ("misi harian", "daily mission", "tugas harian",
                               "daily task")):
        saran.append("Misi harian terlihat: selesaikan yang termurah/"
                     "tercepat dulu, klaim sebelum hangus.")
    if any(p in ctx for p in ("energi", "energy", "stamina")):
        saran.append("Energi/stamina terlihat: habiskan sebelum penuh "
                     "agar tidak terbuang; jangan beli energi.")
    if any(p in ctx for p in ("penghasilan offline", "offline earnings",
                               "selamat datang kembali", "welcome back")):
        saran.append("Penghasilan offline menunggu: klaim dulu sebelum "
                     "farming; ganda via iklan hanya bila nilainya besar.")
    if any(p in ctx for p in ("upgrade", "tingkatkan", "naikkan level")):
        saran.append("Upgrade terlihat: hanya yang membuka zona/mekanik "
                     "baru atau menaikkan penghasilan terukur dari mata "
                     "uang game; kosmetik/gacha/paket diskon = jebakan.")
    if not saran:
        saran.append("Belum ada penanda misi/energi/upgrade di layar "
                     "teramati; ikuti urutan prioritas progres umum.")
    return {"saran": saran,
            "urutan_prioritas": brain["strategi_progres"]["urutan_prioritas"],
            "upgrade_jebakan": brain["strategi_progres"]["upgrade_jebakan"],
            "batas_berhenti": brain["strategi_progres"]["batas_berhenti"]}


def plan(observations, package="", profile=None, brain=None):
    """Susun chip_gamer untuk profil: mekanik + gerakan + strategi +
    ekonomi iklan + risiko + keadaan pembelajaran. Inilah yang disimpan
    di profil per game dan dibaca loop otak berikutnya."""
    brain = brain or load_brain()
    mekanik = detect_mechanic(observations, package, brain)
    pembelajaran = {}
    if profile:
        pembelajaran = dict((profile.get("chip_gamer") or {})
                            .get("pembelajaran", {}))
    pembelajaran.setdefault("gerakan_sukses", 0)
    pembelajaran.setdefault("gerakan_gagal", 0)
    pembelajaran.setdefault("faktor_interval", 1.0)
    pembelajaran.setdefault("pintu_iklan_terbukti_membayar", [])
    pembelajaran.setdefault("pintu_iklan_tidak_membayar", [])
    gerakan = dict(mekanik.get("gerakan") or {})
    if gerakan.get("interval_ms"):
        gerakan["interval_ms_efektif"] = int(
            gerakan["interval_ms"] * pembelajaran["faktor_interval"])
    return {
        "format": brain["format"], "versi_chip": brain["versi"],
        "mekanik": mekanik["mekanik"], "nama_mekanik": mekanik["nama"],
        "keyakinan_mekanik": mekanik["keyakinan"],
        "bukti_mekanik": mekanik["bukti"],
        "gerakan": gerakan,
        "strategi_genre": mekanik.get("strategi", []),
        "risiko_genre": mekanik.get("risiko", []),
        "catatan_game": mekanik.get("catatan_game", ""),
        "pintu_iklan_game": mekanik.get("pintu_iklan_game", ""),
        "progres": progression_advice(observations, brain),
        "ekonomi_iklan": {
            "kapan_layak": brain["ekonomi_iklan"]["kapan_layak"],
            "prioritas_pintu": brain["ekonomi_iklan"]["prioritas_pintu"],
            "menutup_iklan": brain["ekonomi_iklan"]["menutup_iklan"],
            "verifikasi_reward":
                brain["ekonomi_iklan"]["verifikasi_reward"]},
        "risiko": brain["manajemen_risiko"],
        "pembelajaran": pembelajaran,
    }


def gesture_command(profile, screen=None):
    """Perintah gerakan mekanik untuk layar gameplay, dari chip profil.

    Mengembalikan {aksi:'gerakan', perintah, interval_ms, alasan} atau
    None bila mekanik belum terdeteksi/keyakinan rendah (amati lagi).
    Gerakan hanya untuk area main aman; tidak pernah tombol berisiko.
    """
    chip = (profile or {}).get("chip_gamer") or {}
    gerakan = chip.get("gerakan") or {}
    if not chip.get("mekanik") or not gerakan.get("perintah"):
        # profil lama tanpa chip: deteksi langsung dari layar sekarang
        if screen:
            det = detect_mechanic([screen], (profile or {}).get("package", ""))
            if det["mekanik"] and det["keyakinan"] >= 0.6:
                gerakan = det["gerakan"]
                chip = {"mekanik": det["mekanik"],
                        "keyakinan_mekanik": det["keyakinan"]}
    if not gerakan.get("perintah") or \
            (chip.get("keyakinan_mekanik") or 0) < 0.6:
        return None
    return {"aksi": "gerakan", "perintah": gerakan["perintah"],
            "jenis_gerakan": gerakan.get("jenis", ""),
            "interval_ms": gerakan.get("interval_ms_efektif")
            or gerakan.get("interval_ms", 800),
            "mekanik": chip.get("mekanik"),
            "alasan": f"gerakan mekanik {chip.get('mekanik')}: "
                      f"{gerakan.get('catatan', '')}".strip()}


def adapt(profile, keputusan, berhasil, saldo_berubah=None):
    """Pembelajaran adaptif: sesuaikan chip dari hasil satu aksi.

    - Gerakan/ketukan sukses: keyakinan mekanik naik sedikit.
    - Gagal berulang: interval diperlambat (faktor naik, maks 2x) dan
      keyakinan mekanik turun; gagal terus = inspeksi ulang, bukan
      pengulangan membabi buta.
    - Pintu iklan: saldo berubah = terbukti membayar (prioritas naik),
      tidak berubah = ditandai tidak membayar.
    Mengembalikan entri pembelajaran yang dicatat.
    """
    chip = profile.setdefault("chip_gamer", plan([], profile.get("package", "")))
    belajar = chip.setdefault("pembelajaran", {
        "gerakan_sukses": 0, "gerakan_gagal": 0, "faktor_interval": 1.0,
        "pintu_iklan_terbukti_membayar": [],
        "pintu_iklan_tidak_membayar": []})
    peran = (keputusan or {}).get("peran") or (keputusan or {}).get("aksi")
    entri = {"peran": peran, "label": (keputusan or {}).get("label"),
             "berhasil": bool(berhasil), "saldo_berubah": saldo_berubah}
    if berhasil:
        belajar["gerakan_sukses"] += 1
        chip["keyakinan_mekanik"] = min(
            0.99, round((chip.get("keyakinan_mekanik") or 0.5) + 0.02, 3))
        # sukses beruntun: interval boleh kembali mendekati normal
        belajar["faktor_interval"] = max(
            1.0, round(belajar["faktor_interval"] * 0.95, 3))
    else:
        belajar["gerakan_gagal"] += 1
        chip["keyakinan_mekanik"] = max(
            0.1, round((chip.get("keyakinan_mekanik") or 0.5) - 0.08, 3))
        belajar["faktor_interval"] = min(
            2.0, round(belajar["faktor_interval"] * 1.25, 3))
        entri["penyesuaian"] = (
            f"interval gerakan diperlambat x{belajar['faktor_interval']}; "
            "gagal berulang -> inspeksi ulang mekanik")
    gerakan = chip.get("gerakan") or {}
    if gerakan.get("interval_ms"):
        gerakan["interval_ms_efektif"] = int(
            gerakan["interval_ms"] * belajar["faktor_interval"])
    if peran == "buka_iklan_berhadiah" and saldo_berubah is not None:
        label = (keputusan or {}).get("label", "")
        daftar = belajar["pintu_iklan_terbukti_membayar"] if saldo_berubah \
            else belajar["pintu_iklan_tidak_membayar"]
        if label and label not in daftar:
            daftar.append(label)
        entri["pintu_iklan"] = ("terbukti membayar (saldo berubah)"
                                if saldo_berubah else
                                "tidak terbukti membayar (saldo tetap)")
    belajar.setdefault("riwayat", []).append(entri)
    return entri
