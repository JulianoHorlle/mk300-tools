import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mk300tools.prompt import build_system_prompt  # noqa: E402


class TestPrompt(unittest.TestCase):
    def test_includes_schema_and_catalogs(self):
        prompt = build_system_prompt()
        self.assertIn('"amp"', prompt)
        self.assertIn("model_index", prompt)
        # spot-check a couple of real catalog entries make it into the text
        self.assertIn("J900_HV", prompt)
        self.assertIn("TS8", prompt)
        self.assertIn("AC-SeVin", prompt)

    def test_no_encoding_artifacts(self):
        prompt = build_system_prompt()
        self.assertNotIn("�", prompt)  # replacement character


if __name__ == "__main__":
    unittest.main()
