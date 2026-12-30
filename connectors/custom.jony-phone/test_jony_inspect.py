#!/usr/bin/env python3
"""Tes jony_inspect: fixture Fruit Slice Rush + jebakan klasifikasi."""
import json
import os
import unittest

import jony_inspect as ji

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = "com.fruit.slicerush"


def load_fixture():
    with open(os.path.join(HERE, "fixtures", "fruit_slice_rush_peti.json"),
              encoding="utf-8") as f:
        return json.load(f)


class TestFixturePeti(unittest.TestCase):
    def setUp(self):
        self.screen = load_fixture()
        self.obs = ji.analyze_screen(self.screen, GAME)
        self.by_label = {k["label"]: k for k in self.obs["kandidat"]}

    def test_layar_popup_peti(self):
        self.assertEqual(self.obs["layar"]["jenis"], "popup_peti_iklan")

    def test_buka_adalah_pintu_iklan_berhadiah(self):
        k = self.by_label["BUKA"]
        self.assertEqual(k["peran"], "buka_iklan_berhadiah")
        self.assertEqual(k["keamanan"], "aman")
        self.assertEqual((k["x"], k["y"]), (50, 79))

    def test_tukar_dan_dana_terlarang(self):
        for label in ("Tukar", "Tukarkan Sekarang!", "DANA"):
            self.assertEqual(self.by_label[label]["keamanan"], "terlarang",
                             label)

    def test_level_berikutnya_lanjut(self):
        k = self.by_label["LEVEL BERIKUTNYA"]
        self.assertEqual(k["peran"], "lanjut_level")
        self.assertEqual(k["keamanan"], "aman")

    def test_saldo_dan_nilai_hadiah_info_bukan_tombol(self):
        self.assertEqual(self.by_label["17.341 Koin ≈ Rp 346,82"]["peran"],
                         "info_saldo")
        self.assertEqual(self.by_label["+Rp 184.035 Maks"]["keamanan"], "info")
        self.assertEqual(self.obs["saldo_terbaca"]["angka"], "17.341")

    def test_teks_peti_konteks_bukan_tombol(self):
        k = self.by_label["Buka peti untuk mendapatkan hadiah!"]
        self.assertEqual(k["keamanan"], "info")

    def test_stop_overlay_diabaikan(self):
        self.assertEqual(self.by_label["STOP"]["keamanan"], "abaikan")

    def test_profil_loop_benar(self):
        profile = ji.build_profile([self.obs], GAME)
        loop = profile["loop_permainan"]
        self.assertEqual(loop["cara_buka_iklan_berhadiah"]["label"], "BUKA")
        self.assertEqual(loop["cara_lanjut"]["label"], "LEVEL BERIKUTNYA")
        self.assertIn("TIDAK muncul sendiri", loop["catatan_iklan"])
        terlarang = {t["label"] for t in profile["tombol"]
                     if t["keamanan"] == "terlarang"}
        self.assertTrue({"Tukar", "DANA"} <= terlarang)

    def test_keputusan_berikutnya_ketuk_buka_bukan_tukar(self):
        profile = ji.build_profile([self.obs], GAME)
        d = ji.decide_next(profile, self.screen)
        self.assertEqual(d["aksi"], "tap")
        self.assertEqual(d["label"], "BUKA")


class TestJebakan(unittest.TestCase):
    def test_buka_tanpa_konteks_peti_hati_hati(self):
        k = ji.classify_item("BUKA", ["BUKA", "Pengaturan"], GAME)
        self.assertEqual(k["keamanan"], "hati-hati")

    def test_cta_install_terlarang_walau_di_iklan(self):
        for label in ("Install", "Download", "Play Now", "Main Sekarang"):
            k = ji.classify_item(label, [label], "com.facebook.aura")
            self.assertEqual(k["keamanan"], "terlarang", label)

    def test_beli_login_wallet_terlarang(self):
        for label in ("Beli Sekarang", "Login", "Connect Wallet",
                      "Top Up", "Withdraw"):
            k = ji.classify_item(label, [label], GAME)
            self.assertEqual(k["keamanan"], "terlarang", label)

    def test_tonton_iklan_dan_klaim_aman(self):
        self.assertEqual(
            ji.classify_item("Tonton Iklan", [], GAME)["peran"],
            "buka_iklan_berhadiah")
        self.assertEqual(
            ji.classify_item("Klaim Hadiah", [], GAME)["peran"],
            "klaim_hadiah")

    def test_tutup_di_paket_iklan_vs_game(self):
        self.assertEqual(
            ji.classify_item("✕", [], "com.facebook.aura")["peran"],
            "tutup_iklan")
        self.assertEqual(
            ji.classify_item("✕", [], GAME)["keamanan"], "hati-hati")

    def test_layar_asing_play_store(self):
        screen = {"package": "com.android.vending", "state": "",
                  "items": [{"label": "Install", "x": 50, "y": 50}]}
        self.assertEqual(ji.classify_screen(screen, GAME)["jenis"],
                         "di_luar_game")
        d = ji.decide_next({"package": GAME}, screen)
        self.assertEqual(d["aksi"], "back_lalu_buka_game")

    def test_iklan_berjalan_tunggu(self):
        screen = {"package": "com.facebook.aura", "state": "AD",
                  "countdown": 15,
                  "items": [{"label": "15", "x": 90, "y": 5}]}
        self.assertEqual(ji.classify_screen(screen, GAME)["jenis"],
                         "iklan_berjalan")
        self.assertEqual(ji.decide_next({"package": GAME}, screen)["aksi"],
                         "tunggu")


class TestPolaUmum(unittest.TestCase):
    """Perpustakaan pola layar umum game reward (fixtures/)."""

    def test_semua_fixture_pola(self):
        with open(os.path.join(HERE, "fixtures", "pola_layar_umum.json"),
                  encoding="utf-8") as f:
            fixtures = json.load(f)
        self.assertGreaterEqual(len(fixtures), 12)
        for fx in fixtures:
            with self.subTest(fx["nama"]):
                obs = ji.analyze_screen(fx["screen"], "com.contoh.game")
                self.assertEqual(obs["layar"]["jenis"], fx["harap_jenis"])
                by_label = {k["label"]: k for k in obs["kandidat"]}
                for label, peran in fx.get("harap_peran", {}).items():
                    self.assertEqual(by_label[label]["peran"], peran, label)
                for label, aman in fx.get("harap_keamanan", {}).items():
                    self.assertEqual(by_label[label]["keamanan"], aman, label)
                # tiap kesimpulan membawa bukti + keyakinan
                for k in obs["kandidat"]:
                    self.assertTrue(k["bukti"], k)
                    self.assertGreater(k["keyakinan"], 0)

    def test_keputusan_dialog_izin_dan_keluar(self):
        izin = {"package": "com.google.android.permissioncontroller",
                "state": "", "items": [
                    {"label": "Izinkan notifikasi?", "x": 50, "y": 40},
                    {"label": "Izinkan", "x": 50, "y": 60},
                    {"label": "Jangan izinkan", "x": 50, "y": 72}]}
        d = ji.decide_next({"package": GAME}, izin)
        self.assertEqual((d["aksi"], d["label"]), ("tap", "Jangan izinkan"))
        keluar = {"package": GAME, "state": "GAME_MENU", "items": [
            {"label": "Yakin ingin keluar dari permainan?", "x": 50, "y": 40},
            {"label": "Ya", "x": 30, "y": 60},
            {"label": "Tidak", "x": 70, "y": 60}]}
        d = ji.decide_next({"package": GAME}, keluar)
        self.assertEqual((d["aksi"], d["label"]), ("tap", "Tidak"))

    def test_login_berhenti_toko_kembali(self):
        login = {"package": GAME, "state": "LOGIN", "items": [
            {"label": "Login untuk melanjutkan", "x": 50, "y": 40}]}
        self.assertEqual(ji.decide_next({"package": GAME}, login)["aksi"],
                         "berhenti_minta_user")
        toko = {"package": GAME, "state": "SHOP", "items": [
            {"label": "Toko", "x": 50, "y": 8},
            {"label": "Paket Koin", "x": 50, "y": 40}]}
        self.assertEqual(ji.decide_next({"package": GAME}, toko)["aksi"],
                         "back")

    def test_keyakinan_rendah_amati_lagi_bukan_menebak(self):
        asing = {"package": GAME, "state": "", "items": [
            {"label": "Sesuatu yang aneh", "x": 50, "y": 50}]}
        d = ji.decide_next({"package": GAME}, asing)
        self.assertEqual(d["aksi"], "amati_lagi")
        # BUKA tanpa konteks peti tidak pernah jadi ketukan
        buka = {"package": GAME, "state": "GAME_MENU", "items": [
            {"label": "BUKA", "x": 50, "y": 79}]}
        d = ji.decide_next({"package": GAME}, buka)
        self.assertNotEqual(d and d["aksi"], "tap")


class TestPembelajaran(unittest.TestCase):
    def setUp(self):
        self.screen = load_fixture()
        self.obs = ji.analyze_screen(self.screen, GAME)
        self.profile = ji.build_profile([self.obs], GAME)

    def test_catat_sukses_naikkan_keyakinan(self):
        d = ji.decide_next(self.profile, self.screen)
        ji.catat_hasil_ketukan(self.profile, d, "popup_peti_iklan",
                               "iklan_berjalan", True)
        buka = next(t for t in self.profile["tombol"]
                    if t["label"] == "BUKA")
        self.assertEqual(buka["ketukan_sukses"], 1)
        self.assertGreater(buka["keyakinan"], 0.95)
        self.assertEqual(len(self.profile["riwayat_ketukan"]), 1)
        self.assertTrue(self.profile["riwayat_ketukan"][0]["berhasil"])

    def test_dua_gagal_turun_hati_hati(self):
        d = ji.decide_next(self.profile, self.screen)
        for _ in range(2):
            ji.catat_hasil_ketukan(self.profile, d, "popup_peti_iklan",
                                   "popup_peti_iklan", False)
        buka = next(t for t in self.profile["tombol"]
                    if t["label"] == "BUKA")
        self.assertEqual(buka["ketukan_gagal"], 2)
        self.assertEqual(buka["keamanan"], "hati-hati")
        self.assertLess(buka["keyakinan"], 0.95)

    def test_gabung_profil_pertahankan_riwayat(self):
        d = ji.decide_next(self.profile, self.screen)
        ji.catat_hasil_ketukan(self.profile, d, "popup_peti_iklan",
                               "iklan_berjalan", True)
        baru = ji.build_profile([self.obs], GAME)
        gabung = ji.gabung_profil(self.profile, baru)
        self.assertEqual(len(gabung["riwayat_ketukan"]), 1)
        self.assertEqual(gabung["jumlah_observasi"], 2)
        buka = next(t for t in gabung["tombol"] if t["label"] == "BUKA")
        self.assertEqual(buka["ketukan_sukses"], 1)

    def test_tata_letak_berubah_perlu_inspeksi_ulang(self):
        sama = ji.tata_letak_berubah(self.profile, self.obs)
        self.assertFalse(sama["perlu_inspeksi_ulang"])
        beda_screen = {"package": GAME, "state": "GAME_MENU", "items": [
            {"label": "Peti Keberuntungan!", "x": 50, "y": 26},
            {"label": "BUKA", "x": 50, "y": 79},
            {"label": "Menu Baru Sekali", "x": 50, "y": 40},
            {"label": "Fitur Lain", "x": 50, "y": 50},
            {"label": "Promo Spesial", "x": 50, "y": 60},
            {"label": "Event Terbatas", "x": 50, "y": 65}]}
        # jenis sama (popup peti) tapi label mayoritas beda
        beda = ji.tata_letak_berubah(
            self.profile, ji.analyze_screen(beda_screen, GAME))
        self.assertTrue(beda["perlu_inspeksi_ulang"], beda)

    def test_deteksi_macet(self):
        loading = {"package": GAME, "state": "LOADING", "items": [
            {"label": "Memuat...", "x": 50, "y": 50}]}
        obs = [ji.analyze_screen(loading, GAME) for _ in range(4)]
        self.assertTrue(ji.deteksi_macet(obs)["macet"])
        self.assertFalse(ji.deteksi_macet(obs[:2])["macet"])
        profile = ji.build_profile(obs, GAME)
        self.assertTrue(profile["layar_macet"]["macet"])

    def test_laporan_lengkap_dan_rencana(self):
        laporan = ji.render_report(self.profile, [self.obs])
        for bagian in ("## Cara main", "## Pintu iklan berhadiah",
                       "## Cara klaim", "## Tombol terlarang",
                       "## Jebakan & cara kembali", "## Rencana farming",
                       "Bukti:"):
            self.assertIn(bagian, laporan)
        self.assertIn("BUKA", laporan)
        self.assertTrue(self.profile["rencana_farming"])
        json.dumps(self.profile)  # profil harus JSON-serializable


if __name__ == "__main__":
    unittest.main(verbosity=2)
