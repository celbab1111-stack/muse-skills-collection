#!/usr/bin/env python3
"""Tes chip otak gamer: deteksi mekanik genre, gerakan, ekonomi iklan,
integrasi profil inspeksi + loop otak, pembelajaran adaptif."""
import json
import os
import unittest

import gamer_brain as gb
import jony_brain as jb
import jony_inspect as ji

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = "com.fruit.slicerush"


def load(name):
    with open(os.path.join(HERE, "fixtures", name), encoding="utf-8") as f:
        return json.load(f)


class TestBasisPengetahuan(unittest.TestCase):
    def test_chip_lengkap(self):
        brain = gb.load_brain()
        self.assertEqual(brain["format"], "jony-gamer-brain/1")
        genre = {g["id"] for g in brain["genre"]}
        for wajib in ("lempar_timing", "sapuan_potong", "ketuk_klik",
                      "idle_clicker", "merge", "puzzle", "runner",
                      "tembak_aim", "balap", "strategi", "rpg_farming",
                      "simulasi", "kartu", "trivia"):
            self.assertIn(wajib, genre)
        for g in brain["genre"]:
            self.assertTrue(g["penanda"] and g["gerakan"]["perintah"]
                            and g["strategi"] and g["risiko"], g["id"])
        self.assertTrue(brain["strategi_progres"]["upgrade_jebakan"])
        self.assertTrue(brain["ekonomi_iklan"]["pintu_iklan"])
        self.assertTrue(brain["manajemen_risiko"]["terlarang_selalu"])
        self.assertIn(GAME, brain["game_dikenal"])


class TestDeteksiGenre(unittest.TestCase):
    def test_semua_fixture_genre(self):
        for fx in load("genre_gamer.json"):
            with self.subTest(fx["nama"]):
                obs = ji.analyze_screen(fx["screen"], fx["package"])
                det = gb.detect_mechanic([obs], fx["package"])
                self.assertEqual(det["mekanik"], fx["harap_mekanik"])
                self.assertEqual(det["gerakan"]["perintah"],
                                 fx["harap_perintah"])
                self.assertGreaterEqual(det["keyakinan"], 0.6)
                # profil membawa chip + gerakan yang sama
                profile = ji.build_profile([obs], fx["package"])
                chip = profile["chip_gamer"]
                self.assertEqual(chip["mekanik"], fx["harap_mekanik"])
                self.assertEqual(chip["gerakan"]["perintah"],
                                 fx["harap_perintah"])
                # keputusan gameplay = gerakan mekanik, bukan tombol lain
                d = ji.decide_next(profile, fx["screen"])
                self.assertEqual(d["aksi"], "gerakan", fx["nama"])
                self.assertEqual(d["perintah"], fx["harap_perintah"])

    def test_lempar_bukan_sapuan_dan_tukar_tidak_diketuk(self):
        fx = load("genre_gamer.json")[0]
        obs = ji.analyze_screen(fx["screen"], GAME)
        profile = ji.build_profile([obs], GAME)
        perintah, keterangan, keputusan = jb.decide_action(
            profile, fx["screen"], GAME)
        self.assertEqual(perintah, "tap:50,65")  # ketuk tengah lempar
        self.assertNotIn("swipe", perintah)
        tukar = next(t for t in profile["tombol"] if t["label"] == "Tukar")
        self.assertEqual(tukar["keamanan"], "terlarang")

    def test_mekanik_tidak_dikenal_amati_bukan_tebak(self):
        screen = {"package": "com.contoh.aneh", "state": "PLAYING",
                  "items": [{"label": "Sesuatu", "x": 50, "y": 50}]}
        det = gb.detect_mechanic([ji.analyze_screen(screen)], "com.contoh.aneh")
        self.assertIsNone(det["mekanik"])
        profile = ji.build_profile([ji.analyze_screen(screen)],
                                   "com.contoh.aneh")
        self.assertIsNone(gb.gesture_command(profile, screen))


class TestEkonomiIklan(unittest.TestCase):
    def test_prioritas_pintu_iklan(self):
        peti = gb.assess_reward_offer(
            "BUKA", ["Peti Keberuntungan!", "Buka peti untuk hadiah!"])
        ganda = gb.assess_reward_offer("Gandakan Hadiah", [])
        roda = gb.assess_reward_offer("Putar Roda Keberuntungan", [])
        self.assertEqual(peti["jenis_pintu"], "peti_sesudah_level")
        self.assertGreater(peti["skor_prioritas"], roda["skor_prioritas"])
        self.assertGreater(ganda["skor_prioritas"], roda["skor_prioritas"])
        self.assertTrue(peti["layak"])
        self.assertFalse(roda["layak"])

    def test_gandakan_didahulukan_sebelum_klaim(self):
        screen = {"package": "com.contoh.game", "state": "GAME_MENU",
                  "items": [
                      {"label": "Selamat Anda memenangkan hadiah!",
                       "x": 50, "y": 30},
                      {"label": "Klaim", "x": 50, "y": 70},
                      {"label": "Gandakan Hadiah", "x": 50, "y": 82}]}
        profile = ji.build_profile(
            [ji.analyze_screen(screen, "com.contoh.game")], "com.contoh.game")
        d = ji.decide_next(profile, screen)
        self.assertEqual(d["label"], "Gandakan Hadiah")
        self.assertGreaterEqual(d["nilai_iklan"]["skor_prioritas"], 85)

    def test_peti_fruit_slice_loop_otak_ketuk_buka(self):
        screen = load("fruit_slice_rush_peti.json")
        profile = ji.build_profile([ji.analyze_screen(screen, GAME)], GAME)
        self.assertEqual(profile["chip_gamer"]["mekanik"], "lempar_timing")
        perintah, keterangan, keputusan = jb.decide_action(
            profile, screen, GAME)
        self.assertEqual(perintah, "tap:50,79")  # BUKA, bukan Tukar 81,9
        self.assertEqual(keputusan["peran"], "buka_iklan_berhadiah")


class TestStrategiDanPembelajaran(unittest.TestCase):
    def test_saran_progres_dari_layar(self):
        fx = {f["nama"]: f for f in load("genre_gamer.json")}
        idle = ji.analyze_screen(fx["idle_clicker"]["screen"],
                                 fx["idle_clicker"]["package"])
        saran = " ".join(gb.progression_advice([idle])["saran"])
        self.assertIn("offline", saran.lower())
        merge = ji.analyze_screen(fx["merge"]["screen"],
                                  fx["merge"]["package"])
        saran = " ".join(gb.progression_advice([merge])["saran"])
        self.assertIn("Misi harian", saran)
        self.assertIn("Energi", saran)

    def test_adaptasi_gagal_perlambat_interval(self):
        screen = load("fruit_slice_rush_peti.json")
        profile = ji.build_profile([ji.analyze_screen(screen, GAME)], GAME)
        chip = profile["chip_gamer"]
        self.assertEqual(chip["gerakan"]["interval_ms_efektif"], 650)
        d = ji.decide_next(profile, screen)
        ji.catat_hasil_ketukan(profile, d, "popup_peti_iklan",
                               "popup_peti_iklan", False,
                               saldo_berubah=False)
        belajar = chip["pembelajaran"]
        self.assertEqual(belajar["gerakan_gagal"], 1)
        self.assertGreater(belajar["faktor_interval"], 1.0)
        self.assertGreater(chip["gerakan"]["interval_ms_efektif"], 650)
        self.assertIn("BUKA", belajar["pintu_iklan_tidak_membayar"])

    def test_pintu_terbukti_membayar_dicatat(self):
        screen = load("fruit_slice_rush_peti.json")
        profile = ji.build_profile([ji.analyze_screen(screen, GAME)], GAME)
        d = ji.decide_next(profile, screen)
        ji.catat_hasil_ketukan(profile, d, "popup_peti_iklan",
                               "klaim_hadiah", True, saldo_berubah=True)
        belajar = profile["chip_gamer"]["pembelajaran"]
        self.assertIn("BUKA", belajar["pintu_iklan_terbukti_membayar"])
        # gabung profil mempertahankan pembelajaran chip
        baru = ji.build_profile([ji.analyze_screen(screen, GAME)], GAME)
        gabung = ji.gabung_profil(profile, baru)
        self.assertIn("BUKA", gabung["chip_gamer"]["pembelajaran"]
                      ["pintu_iklan_terbukti_membayar"])

    def test_laporan_memuat_chip_gamer(self):
        screen = load("fruit_slice_rush_peti.json")
        obs = ji.analyze_screen(screen, GAME)
        profile = ji.build_profile([obs], GAME)
        laporan = ji.render_report(profile, [obs])
        for bagian in ("## Chip otak gamer", "Lempar / timing",
                       "tap:50,65", "Peti Keberuntungan",
                       "Ekonomi iklan", "Pembelajaran"):
            self.assertIn(bagian, laporan)
        json.dumps(profile)  # profil + chip harus JSON-serializable


if __name__ == "__main__":
    unittest.main(verbosity=2)
