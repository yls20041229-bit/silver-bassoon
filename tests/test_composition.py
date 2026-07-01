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

    def test_push_transition_keeps_incoming_scene_visible(self):
        push_function = re.search(r"function push\(.*?\n\s*}\n", self.html, re.DOTALL)
        self.assertIsNotNone(push_function)
        self.assertRegex(push_function.group(0), r"\{ x: 0, opacity: 1, duration: duration")

    def test_required_sales_copy_is_visible(self):
        for text in ("德荷比卢", "9月27日", "20人", "入内参观", "一价全包", "38800元", "点个小红心"):
            self.assertIn(text, self.html)

    def test_scene_two_copy_stays_opposite_left_host(self):
        scene_two = re.search(r'<section id="scene-2".*?</section>', self.html, re.DOTALL)
        self.assertIsNotNone(scene_two)
        self.assertIn('class="hero-copy right enter"', scene_two.group(0))

    def test_scenic_sequence_avoids_repeated_shots(self):
        scene_three = re.search(r'<section id="scene-3".*?</section>', self.html, re.DOTALL).group(0)
        scene_four = re.search(r'<section id="scene-4".*?</section>', self.html, re.DOTALL).group(0)
        self.assertNotIn("v-s3-castle-repeat", scene_three)
        self.assertNotIn("v-s4-boat-repeat", scene_four)
        self.assertIn("heidelberg-autumn-wide.jpg", scene_three)
        self.assertIn("tour-bus.mp4", scene_four)
        self.assertNotIn("giethoorn.mp4", scene_four[:scene_four.index('id="s4-3"')])

    def test_audio_uses_music_without_source_ambience(self):
        self.assertIn('id="bgm"', self.html)
        self.assertIn('assets/audio/background-music.mp3', self.html)
        self.assertNotIn('id="ambience-', self.html)

    def test_media_cards_stay_below_host_faces(self):
        self.assertRegex(self.html, r'\.food-card\s*\{[^}]*left:\s*62px;[^}]*top:\s*900px;')
        self.assertRegex(self.html, r'\.proof-card\s*\{[^}]*right:\s*64px;[^}]*top:\s*1000px;')

    def test_captions_share_fixed_left_alignment(self):
        caption_rule = re.search(r'\.caption\s*\{(.*?)\}', self.html, re.DOTALL).group(1)
        self.assertIn("height: 138px", caption_rule)
        self.assertIn("justify-content: flex-start", caption_rule)
        self.assertIn("text-align: left", caption_rule)


if __name__ == "__main__":
    unittest.main()
