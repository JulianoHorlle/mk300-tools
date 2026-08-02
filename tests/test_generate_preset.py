import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from mk300tools import block_enabled_map, load  # noqa: E402
from generate_preset import DEFAULT_BASE, generate  # noqa: E402

SPEC_PATH = ROOT / "samples" / "tone_specs" / "example_high_gain.json"


class TestGeneratePreset(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
        self.preset = generate(self.spec, DEFAULT_BASE)

    def test_header_fields(self):
        self.assertEqual(self.preset.name, "AI High Gain")
        self.assertEqual(self.preset.bpm, 120)
        self.assertEqual(self.preset.preset_vol, 65)

    def test_amp_resolved_by_name(self):
        # "J900_HV" is manual item #4 -> zero-based index 3
        self.assertEqual(self.preset.amp.model, 3)
        self.assertEqual(self.preset.amp.gain, 75)

    def test_ds_and_cab_resolved_by_name(self):
        self.assertEqual(self.preset.ds.model, 1)  # "TS8" -> manual item #2
        self.assertEqual(self.preset.cab.model, 9)  # "MAR1960_412" -> item #10

    def test_cab_high_cut_scaled_from_hz(self):
        self.assertEqual(self.preset.cab.high_cut_hz, 8000)
        self.assertEqual(self.preset.cab.high_cut_raw, 80)

    def test_enabled_flags_set_and_untouched_blocks_keep_base_state(self):
        enabled = block_enabled_map(self.preset.raw)
        self.assertTrue(enabled["GATE"])
        self.assertTrue(enabled["DS"])
        self.assertTrue(enabled["CAB"])
        self.assertTrue(enabled["DLY"])
        self.assertTrue(enabled["REV"])
        # not mentioned in the spec -> preserved from the base preset
        base_enabled = block_enabled_map(load(DEFAULT_BASE).raw)
        self.assertEqual(enabled["MOD"], base_enabled["MOD"])
        self.assertEqual(enabled["WAH"], base_enabled["WAH"])
        self.assertEqual(enabled["EQ"], base_enabled["EQ"])

    def test_round_trip_and_unmapped_region_preserved(self):
        out_path = ROOT / "tests" / "_tmp_generated.dzh"
        try:
            from mk300tools import save
            save(out_path, self.preset)
            reloaded = load(out_path)
            self.assertEqual(reloaded.name, "AI High Gain")
            self.assertEqual(reloaded.amp.model, 3)
            base = load(DEFAULT_BASE)
            # tail of the file (well past any mapped block) must be untouched
            self.assertEqual(out_path.read_bytes()[300:], base.raw[300:])
        finally:
            out_path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
