import json
import unittest
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]


class TimelineTests(unittest.TestCase):
    def setUp(self):
        manifest_path = PROJECT / "timeline.json"
        self.assertTrue(manifest_path.exists(), "timeline.json must exist")
        self.manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    def test_timeline_contract(self):
        scenes = self.manifest["scenes"]
        self.assertEqual(10, len(scenes))
        self.assertEqual([f"scene-{i}" for i in range(1, 11)], [s["id"] for s in scenes])
        self.assertEqual(1080, self.manifest["output"]["width"])
        self.assertEqual(1920, self.manifest["output"]["height"])
        self.assertEqual(30, self.manifest["output"]["fps"])
        self.assertEqual(86, sum(scene["duration"] for scene in scenes))
        copy = "".join(scene["narration"] for scene in scenes)
        for required in ("德国", "荷兰", "比利时", "卢森堡", "9月27", "20人", "入内参观", "38800元"):
            self.assertIn(required, copy)


if __name__ == "__main__":
    unittest.main()
