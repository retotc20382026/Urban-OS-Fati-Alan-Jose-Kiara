import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from modules.m1_strings.kmp import build_lps, kmp_search, run  # noqa: E402
from core.data_loader import load_traffic_log  # noqa: E402


def brute(text, pat):
    return [i for i in range(len(text) - len(pat) + 1) if text.startswith(pat, i)]


class TestKMP(unittest.TestCase):
    def test_lps(self):
        self.assertEqual(build_lps("ABABCABAB"), [0, 0, 1, 2, 0, 1, 2, 3, 4])
        self.assertEqual(build_lps("AAAA"), [0, 1, 2, 3])

    def test_patron_rrvar(self):
        self.assertEqual(kmp_search("RRVARRRVAR", "RRVAR"), [0, 5])

    def test_traslapes(self):
        self.assertEqual(kmp_search("AAAA", "AA"), [0, 1, 2])

    def test_sin_coincidencia_y_patron_largo(self):
        self.assertEqual(kmp_search("VVVV", "RR"), [])
        self.assertEqual(kmp_search("VR", "VRVR"), [])

    def test_patron_vacio(self):
        with self.assertRaises(ValueError):
            kmp_search("ABC", "")

    def test_first_only(self):
        self.assertEqual(kmp_search("RRVARRRVAR", "RRVAR", first_only=True), [0])

    def test_contra_fuerza_bruta(self):
        rng = random.Random(7)
        for _ in range(300):
            text = "".join(rng.choices("VRAB", k=rng.randint(0, 60)))
            pat = "".join(rng.choices("VRAB", k=rng.randint(1, 5)))
            self.assertEqual(kmp_search(text, pat), brute(text, pat))


class TestRun(unittest.TestCase):
    def test_loader_une_lineas(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.txt")
            with open(p, "w", encoding="utf-8") as f:
                f.write("VRR\nVAR\n R\n")
            self.assertEqual(load_traffic_log(p), "VRRVARR")

    def test_run(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.txt")
            with open(p, "w", encoding="utf-8") as f:
                f.write("VRRVARRVAR")
            out = run(p, "RRVAR")
            self.assertEqual(out["first_index"], 1)
            self.assertEqual(out["occurrences"], 2)
            self.assertEqual(out["indices"], [1, 5])
            self.assertEqual(out["text_length"], 10)


if __name__ == "__main__":
    unittest.main()