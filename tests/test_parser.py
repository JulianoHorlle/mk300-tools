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
        preset = load(SAMPLES / "MK300_WTWTA FX level 63.dzh")
        self.assertEqual(preset.fx.speed_hz, 4.4)
        self.assertEqual(preset.fx.q, 67)
        self.assertEqual(preset.fx.mix, 100)
        self.assertEqual(preset.fx.width, 60)
        self.assertEqual(preset.fx.level, 63)

    def test_ds_block_cumulative_chain(self):
        preset = load(SAMPLES / "MK300_WTWTA DS bright 77.dzh")
        self.assertEqual(preset.ds.gain, 62)
        self.assertEqual(preset.ds.level, 65)
        self.assertEqual(preset.ds.bass, 76)
        self.assertEqual(preset.ds.middle, 40)
        self.assertEqual(preset.ds.treble, 59)
        self.assertEqual(preset.ds.reso, 10)
        self.assertEqual(preset.ds.presence, 74)
        self.assertEqual(preset.ds.bright, 77)

    def test_eq_block_cumulative_chain(self):
        # 6-band graphic EQ, raw = dB * 2. The 800Hz slot (offset 216)
        # fluctuates through the earlier files in the chain (likely
        # adjacent-slider touch drift, common on graphic-EQ UIs) but lands
        # on the correct value once 800Hz itself is set — check the final
        # file in the chain, where every band's intended value is stable.
        preset = load(SAMPLES / "MK300_WTWTA EQ 3200HZ 7.0.dzh")
        self.assertEqual(preset.eq.hz100_db, 1.5)
        self.assertEqual(preset.eq.hz200_db, 1.0)
        self.assertEqual(preset.eq.hz400_db, 3.0)
        self.assertEqual(preset.eq.hz800_db, 2.5)
        self.assertEqual(preset.eq.hz1600_db, 6.0)
        self.assertEqual(preset.eq.hz3200_db, 7.0)

    def test_eq_negative_cut_round_trips(self):
        # EQ cuts (negative dB) were never exercised on a real device — this
        # only checks that our signed-storage assumption round-trips
        # correctly in the parser, not that it matches real hardware.
        preset = load(SAMPLES / "MK300_WTWTA EQ 3200HZ 7.0.dzh")
        preset.eq.hz100_raw = -6  # -3.0 dB
        out_path = Path(ROOT / "tests" / "_tmp_eq_negative.dzh")
        try:
            save(out_path, preset)
            reloaded = load(out_path)
            self.assertEqual(reloaded.eq.hz100_db, -3.0)
        finally:
            out_path.unlink(missing_ok=True)

    def test_wah_model_isolated_via_efcs(self):
        # samples/dzh/MK300_M-VAVE-CL WAH_X-Wah.dzh vs
        # ..._Wah_Cry-Wah.dzh: differ by exactly one byte (offset 54)
        x_wah = load(SAMPLES / "MK300_M-VAVE-CL WAH_X-Wah.dzh")
        cry_wah = load(SAMPLES / "MK300_M-VAVE-CL Wah_Cry-Wah.dzh")
        self.assertEqual(x_wah.wah.model, 0)
        self.assertEqual(cry_wah.wah.model, 3)

    def test_gate_model_isolated_via_efcs(self):
        # samples/dzh/MK300_M-VAVE-CL GATE-AIGATE.dzh vs ...-HARD GATE.dzh
        ai_gate = load(SAMPLES / "MK300_M-VAVE-CL GATE-AIGATE.dzh")
        hard_gate = load(SAMPLES / "MK300_M-VAVE-CL GATE-HARD GATE.dzh")
        self.assertEqual(ai_gate.gate.model, 0)
        self.assertEqual(hard_gate.gate.model, 2)

    def test_eq_model_isolated_via_efcs(self):
        # samples/dzh/MK300_M-VAVE-CL EQ_Guitar EQ 6.dzh vs
        # ..._EQ Bass EQ 7.dzh: differ by exactly one byte (offset 60)
        guitar_eq = load(SAMPLES / "MK300_M-VAVE-CL EQ_Guitar EQ 6.dzh")
        bass_eq = load(SAMPLES / "MK300_M-VAVE-CL_EQ Bass EQ 7.dzh")
        self.assertEqual(guitar_eq.eq.model, 0)
        self.assertEqual(bass_eq.eq.model, 1)

    def test_cab_model_isolated_via_efcs(self):
        # samples/dzh/MK300_JM-OD*.dzh: exported from M-EFCS, one pair
        # differing by exactly one byte (offset 59) after switching only
        # the CAB model to "4DELUXE REV" (manual list item #4, zero-based 3)
        base = load(SAMPLES / "MK300_JM-OD.dzh")
        changed = load(SAMPLES / "MK300_JM-OD 4DELUXE REV.dzh")
        self.assertEqual(base.cab.model, 2)
        self.assertEqual(changed.cab.model, 3)
        self.assertEqual(base.rev.model, changed.rev.model)  # untouched

    def test_rev_model_isolated_via_efcs(self):
        # samples/dzh/MK300_JM-OD_REV-CLOUD.dzh: same base preset, only
        # the REV model changed (offset 63, all 5 REV params also shift to
        # match Cloud's own defaults — a real side effect of switching type)
        base = load(SAMPLES / "MK300_JM-OD.dzh")
        changed = load(SAMPLES / "MK300_JM-OD_REV-CLOUD.dzh")
        self.assertEqual(base.rev.model, 10)
        self.assertEqual(changed.rev.model, 6)
        self.assertEqual(base.cab.model, changed.cab.model)  # untouched

    def test_cab_block_matches_app_screenshot(self):
        # samples/screenshots/Screenshot_20260802_112634.jpg shows this exact
        # preset's CAB panel: Level=50, Low Cut=20, High Cut=16.6K.
        # Screenshot_20260802_112530.jpg shows its REV panel: type "Plate".
        preset = load(SAMPLES / "MK300_Teste ChatGPT.dzh")
        self.assertEqual(preset.cab.model, 2)  # zero-based: item #3 "3JVM_G12_ECM"
        self.assertEqual(preset.cab.level, 50)
        self.assertEqual(preset.cab.low_cut, 20)
        self.assertEqual(preset.cab.high_cut_hz, 16600)
        self.assertEqual(preset.rev.model, 2)  # "Plate", distinct from WTWTA's "Room" (0)

    def test_cab_mod_dly_rev_match_app_screenshot_wtwta(self):
        # samples/screenshots/Screenshot_20260802_115{154,200,229,235}.jpg
        # show this exact preset's CAB/REV/DLY/MOD panels.
        preset = load(SAMPLES / "MK300_WTWTA INTRO BASE.dzh")
        self.assertEqual(preset.cab.model, 0)  # zero-based: item #1 "1AC-SeVin"
        self.assertEqual(preset.cab.level, 80)
        self.assertEqual(preset.cab.low_cut, 20)
        self.assertEqual(preset.cab.high_cut_hz, 18000)

        self.assertEqual(preset.mod.speed_hz, 1.0)
        self.assertEqual(preset.mod.depth, 50)
        self.assertEqual(preset.mod.mix, 50)

        self.assertEqual(preset.dly.time_ms, 500)
        self.assertEqual(preset.dly.feedback, 30)
        self.assertEqual(preset.dly.mix, 50)

        self.assertEqual(preset.rev.model, 0)  # "Room"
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
