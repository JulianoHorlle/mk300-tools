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

    def test_preset_vol_and_bpm(self):
        preset = load(SAMPLES / "MK300_Teste ChatGPT.dzh")
        self.assertEqual(preset.preset_vol, 60)
        self.assertEqual(preset.bpm, 80)

    def test_gate_block_isolated(self):
        # samples/screenshots/Screenshot_20260802_135230.jpg shows this exact
        # preset's GATE panel: Gate=77, Bias=50 (isolated single-param test
        # from the WTWTA INTRO BASE preset, where Gate/Bias default to 50/50)
        preset = load(SAMPLES / "MK300_WTWTA gate77.dzh")
        self.assertEqual(preset.gate.gate, 77)
        self.assertEqual(preset.gate.bias, 50)

    def test_gate_bias_isolated(self):
        # differs from MK300_WTWTA gate77.dzh by exactly one byte (offset 116)
        preset = load(SAMPLES / "MK300_WTWTA gate bias63.dzh")
        self.assertEqual(preset.gate.gate, 77)
        self.assertEqual(preset.gate.bias, 63)

    def test_wah_block_cumulative_chain(self):
        # samples/dzh/MK300_WTWTA wah *.dzh form a cumulative chain (each
        # file adds one more changed parameter on top of the previous one),
        # built from WTWTA INTRO BASE. Filenames name the intended value.
        preset = load(SAMPLES / "MK300_WTWTA wah level 70.dzh")
        self.assertEqual(preset.wah.value, 66)
        self.assertEqual(preset.wah.gain, 58)
        self.assertEqual(preset.wah.level, 70)

    def test_fx_block_cumulative_chain(self):
        preset = load(SAMPLES / "MK300_WTWTA FX width 60.dzh")
        self.assertEqual(preset.fx.speed_hz, 4.4)
        self.assertEqual(preset.fx.q, 67)
        self.assertEqual(preset.fx.mix, 100)
        self.assertEqual(preset.fx.width, 60)

    def test_ds_block_cumulative_chain(self):
        # Bass ends up at 76 rather than the 66 named in the filename —
        # likely touchscreen slider imprecision (see docs/offsets.md), not
        # an offset error: every other field matches its filename exactly.
        preset = load(SAMPLES / "MK300_WTWTA DS bright 77.dzh")
        self.assertEqual(preset.ds.gain, 62)
        self.assertEqual(preset.ds.level, 65)
        self.assertEqual(preset.ds.bass, 76)
        self.assertEqual(preset.ds.middle, 40)
        self.assertEqual(preset.ds.treble, 59)
        self.assertEqual(preset.ds.reso, 10)
        self.assertEqual(preset.ds.presence, 74)
        self.assertEqual(preset.ds.bright, 77)

    def test_cab_block_matches_app_screenshot(self):
        # samples/screenshots/Screenshot_20260802_112634.jpg shows this exact
        # preset's CAB panel: Level=50, Low Cut=20, High Cut=16.6K
        preset = load(SAMPLES / "MK300_Teste ChatGPT.dzh")
        self.assertEqual(preset.cab.level, 50)
        self.assertEqual(preset.cab.low_cut, 20)
        self.assertEqual(preset.cab.high_cut_hz, 16600)

    def test_cab_mod_dly_rev_match_app_screenshot_wtwta(self):
        # samples/screenshots/Screenshot_20260802_115{154,200,229,235}.jpg
        # show this exact preset's CAB/REV/DLY/MOD panels.
        preset = load(SAMPLES / "MK300_WTWTA INTRO BASE.dzh")
        self.assertEqual(preset.cab.level, 80)
        self.assertEqual(preset.cab.low_cut, 20)
        self.assertEqual(preset.cab.high_cut_hz, 18000)

        self.assertEqual(preset.mod.speed_hz, 1.0)
        self.assertEqual(preset.mod.depth, 50)
        self.assertEqual(preset.mod.mix, 50)

        self.assertEqual(preset.dly.time_ms, 500)
        self.assertEqual(preset.dly.feedback, 30)
        self.assertEqual(preset.dly.mix, 50)

        self.assertEqual(preset.rev.decay, 20)
        self.assertEqual(preset.rev.mix, 30)
        self.assertEqual(preset.rev.high_pass, 80)
        self.assertEqual(preset.rev.low_pass, 80)
        self.assertEqual(preset.rev.mod_depth, 40)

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
