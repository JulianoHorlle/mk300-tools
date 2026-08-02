import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mk300tools import load, save  # noqa: E402

SAMPLES = ROOT / "samples" / "dzh"


class TestParser(unittest.TestCase):
    def test_loads_name(self):
        preset = load(SAMPLES / "MK300_Teste ChatGPT.dzh")
        self.assertEqual(preset.name, "Teste ChatGPT")

    def test_loads_wtwta_name(self):
        preset = load(SAMPLES / "MK300_WTWTA INTRO BASE.dzh")
        self.assertEqual(preset.name, "WTWTA INTRO BASE")

    def test_amp_block_gain51(self):
        preset = load(SAMPLES / "MK300_Teste Gain51.dzh")
        self.assertEqual(preset.amp.gain, 51)
        self.assertEqual(preset.amp.level, 50)

    def test_amp_block_middle51(self):
        preset = load(SAMPLES / "MK300_Teste middle51.dzh")
        self.assertEqual(preset.amp.middle, 51)

    def test_rejects_wrong_size(self):
        with self.assertRaises(ValueError):
            load(__file__)  # this .py file is not 448 bytes

    def test_round_trip(self):
        preset = load(SAMPLES / "MK300_Teste Gain51.dzh")
        out_path = Path(ROOT / "tests" / "_tmp_roundtrip.dzh")
        try:
            save(out_path, preset)
            reloaded = load(out_path)
            self.assertEqual(reloaded.name, preset.name)
            self.assertEqual(reloaded.amp, preset.amp)
            self.assertEqual(out_path.read_bytes(), preset.raw)
        finally:
            out_path.unlink(missing_ok=True)

    def test_round_trip_preserves_unmapped_bytes_on_edit(self):
        preset = load(SAMPLES / "MK300_Teste Gain51.dzh")
        preset.amp.gain = 77
        preset.name = "Novo Nome"
        out_path = Path(ROOT / "tests" / "_tmp_roundtrip_edit.dzh")
        try:
            save(out_path, preset)
            reloaded = load(out_path)
            self.assertEqual(reloaded.name, "Novo Nome")
            self.assertEqual(reloaded.amp.gain, 77)
            # unmapped region (e.g. tail of file) must be untouched
            self.assertEqual(out_path.read_bytes()[300:], preset.raw[300:])
        finally:
            out_path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
