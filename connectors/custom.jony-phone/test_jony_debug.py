#!/usr/bin/env python3
"""Tes protokol debugging jony-debug/1 sisi VM: parsing target
klien, pemetaan perintah loop otak ke domain Input/Target/Page,
dan konversi snapshot DOM menjadi format layar decide_action."""
import unittest

import jony_brain
import jony_phone


class TestParseDebugTarget(unittest.TestCase):
    def test_indeks(self):
        self.assertEqual(jony_phone.parse_debug_target(""), ("", ""))
        self.assertEqual(jony_phone.debug_path("", ""), "/debug")

    def test_domain_metode(self):
        self.assertEqual(
            jony_phone.parse_debug_target("Runtime.evaluateDecision"),
            ("Runtime", "evaluateDecision"))
        self.assertEqual(
            jony_phone.debug_path("DOM", "getDocument"),
            "/debug/DOM/getDocument")

    def test_domain_salah_ditolak(self):
        with self.assertRaises(ValueError):
            jony_phone.parse_debug_target("Debugger.pause")
        with self.assertRaises(ValueError):
            jony_phone.parse_debug_target("Runtime")


class TestCommandToDebug(unittest.TestCase):
    def test_tap(self):
        self.assertEqual(jony_brain.command_to_debug("tap:50,65"),
                         ("Input", "dispatchTap", {"x": 50, "y": 65}))

    def test_swipe_drag(self):
        self.assertEqual(
            jony_brain.command_to_debug("swipe:30,70,70,40")[1],
            "dispatchSwipe")
        self.assertEqual(
            jony_brain.command_to_debug("drag:35,60,65,60,700")[1],
            "dispatchDrag")

    def test_open_back_home_wake(self):
        self.assertEqual(
            jony_brain.command_to_debug("open:com.fruit.slicerush"),
            ("Target", "activateTarget",
             {"package": "com.fruit.slicerush"}))
        self.assertEqual(jony_brain.command_to_debug("back"),
                         ("Page", "navigate", {"action": "back"}))
        self.assertEqual(jony_brain.command_to_debug("wake"),
                         ("Emulation", "setWake", {}))

    def test_tanpa_padanan_fallback(self):
        self.assertIsNone(jony_brain.command_to_debug("start:SEMUA"))
        self.assertIsNone(jony_brain.command_to_debug("stop"))


class TestDomToScreen(unittest.TestCase):
    def test_konversi(self):
        dom = {"package": "com.fruit.slicerush", "state": "CHEST_POPUP",
               "nodes": [
                   {"nodeId": 1, "text": "BUKA", "description": "",
                    "center": {"x": 50, "y": 79},
                    "role": "pintu_iklan", "safety": "aman"},
                   {"nodeId": 4, "text": "Peti Keberuntungan!",
                    "description": "",
                    "center": {"x": 50, "y": 30},
                    "role": "konteks_peti", "safety": "info"},
                   {"nodeId": 5,
                    "text": "Buka peti untuk mendapatkan hadiah!",
                    "description": "",
                    "center": {"x": 50, "y": 45},
                    "role": "konteks_peti", "safety": "info"},
                   {"nodeId": 2, "text": "Tukar", "description": "",
                    "center": {"x": 88, "y": 8},
                    "role": "terlarang", "safety": "terlarang"},
                   {"nodeId": 3, "text": "", "description": "",
                    "center": {"x": 0, "y": 0},
                    "role": "wadah", "safety": "info"},
               ]}
        dec = {"package": "com.fruit.slicerush", "state": "CHEST_POPUP",
               "balance": 21972, "decision": "OPEN_CHEST_AD"}
        sc = jony_brain.dom_to_screen(dom, dec)
        self.assertEqual(sc["package"], "com.fruit.slicerush")
        self.assertEqual(sc["balance"], 21972)
        labels = [i["label"] for i in sc["items"]]
        self.assertEqual(labels[:2], ["BUKA", "Peti Keberuntungan!"])
        # keputusan loop otak tetap mengetuk BUKA, bukan Tukar
        perintah, keterangan, _ = jony_brain.decide_action(
            {"package": "com.fruit.slicerush"}, sc,
            "com.fruit.slicerush")
        self.assertEqual(perintah, "tap:50,79")


if __name__ == "__main__":
    unittest.main()
