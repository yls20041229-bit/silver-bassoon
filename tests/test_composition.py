import re
import unittest
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]


class CompositionTests(unittest.TestCase):
    def setUp(self):
        path = PROJECT / "index.html"
        self.assertTrue(path.exists(), "index.html must exist")
        self.html = path.read_text(encoding="utf-8")

    def test_hyperframes_contract(self):
        self.assertIn('data-composition-id="europe-tour"', self.html)
        self.assertIn('data-width="1080"', self.html)
        self.assertIn('data-height="1920"', self.html)
        self.assertIn('data-duration="86"', self.html)
        self.assertEqual(10, len(re.findall(r'class="scene(?:\s|\")', self.html)))
        self.assertIn('window.__timelines["europe-tour"]', self.html)
        self.assertIn('assets/audio/narration.wav', self.html)

    def test_composition_is_deterministic(self):
        self.assertNotIn("Math.random", self.html)
        self.assertNotIn("Date.now", self.html)
        self.assertNotRegex(self.html, r"repeat\s*:\s*-1")

    def test_required_sales_copy_is_visible(self):
        for text in ("德荷比卢", "9月27日", "20人", "入内参观", "一价全包", "38800元", "点个小红心"):
            self.assertIn(text, self.html)


if __name__ == "__main__":
    unittest.main()
