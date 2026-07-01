import json
import subprocess
import unittest
from pathlib import Path

from PIL import Image


PROJECT = Path(__file__).resolve().parents[1]
VIDEO_ASSETS = (
    "van-gogh-1.mp4",
    "van-gogh-2.mp4",
    "steen-castle.mp4",
    "neuschwanstein.mp4",
    "hotel-lobby.mp4",
    "tour-bus.mp4",
    "beach-cafe.mp4",
    "pork-knuckle.mp4",
    "nuremberg.mp4",
    "wurzburg.mp4",
    "rothenburg.mp4",
    "giethoorn.mp4",
    "airplane.mp4",
)
HOST_ASSETS = ("host-mic.png", "host-one.png", "host-emphasis.png", "host-cta.png")
INSERT_ASSETS = (
    "kinderdijk-windmills.jpg",
    "berlin-new-museum.jpg",
    "heidelberg-autumn.jpg",
    "dutch-herring.jpg",
    "chinese-seven-dishes.jpg",
)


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
        self.assertAlmostEqual(86, sum(scene["duration"] for scene in scenes), places=3)
        copy = "".join(scene["narration"] for scene in scenes)
        for required in ("德国", "荷兰", "比利时", "卢森堡", "9月27", "20人", "入内参观", "38800元"):
            self.assertIn(required, copy)

    def test_scene_boundaries_follow_narration(self):
        expected_starts = [0, 6.078, 13.382, 21.470, 28.823, 33.921, 43.848, 59.227, 68.676, 77.683]
        actual_starts = [scene["start"] for scene in self.manifest["scenes"]]
        for actual, expected in zip(actual_starts, expected_starts):
            self.assertAlmostEqual(expected, actual, places=3)
        for current, following in zip(self.manifest["scenes"], self.manifest["scenes"][1:]):
            self.assertAlmostEqual(following["start"], current["start"] + current["duration"], places=3)
        final_scene = self.manifest["scenes"][-1]
        self.assertAlmostEqual(86, final_scene["start"] + final_scene["duration"], places=3)

    def test_video_assets(self):
        video_dir = PROJECT / "assets" / "video"
        for filename in VIDEO_ASSETS:
            path = video_dir / filename
            self.assertTrue(path.exists(), f"missing normalized asset: {filename}")
            probe = subprocess.run(
                [
                    "ffprobe", "-v", "error", "-select_streams", "v:0",
                    "-show_entries", "stream=codec_name,width,height,r_frame_rate",
                    "-of", "json", str(path),
                ],
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            stream = json.loads(probe.stdout)["streams"][0]
            self.assertEqual("h264", stream["codec_name"])
            self.assertEqual(1080, stream["width"])
            self.assertEqual(1920, stream["height"])
            self.assertEqual("30/1", stream["r_frame_rate"])

    def test_generated_assets(self):
        for filename in HOST_ASSETS:
            path = PROJECT / "assets" / "host" / filename
            self.assertTrue(path.exists(), f"missing host asset: {filename}")
            with Image.open(path) as image:
                self.assertEqual("RGBA", image.mode)
                alpha = image.getchannel("A")
                self.assertEqual(0, alpha.getpixel((0, 0)))
                self.assertEqual(0, alpha.getpixel((image.width - 1, image.height - 1)))
                bbox = alpha.getbbox()
                self.assertIsNotNone(bbox)
                coverage = sum(1 for value in alpha.getdata() if value > 16) / (image.width * image.height)
                self.assertGreater(coverage, 0.2)
                self.assertLess(coverage, 0.85)

        for filename in INSERT_ASSETS:
            path = PROJECT / "assets" / "inserts" / filename
            self.assertTrue(path.exists(), f"missing insert asset: {filename}")
            with Image.open(path) as image:
                self.assertGreaterEqual(image.width, 1024)
                self.assertGreaterEqual(image.height, 1536)
                self.assertGreater(image.height, image.width)

    def test_narration_and_transcript(self):
        audio_dir = PROJECT / "assets" / "audio"
        narration = audio_dir / "narration.wav"
        transcript = audio_dir / "transcript.json"
        self.assertTrue(narration.exists(), "narration.wav must exist")
        probe = subprocess.run(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(narration),
            ],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        duration = float(probe.stdout.strip())
        self.assertGreaterEqual(duration, 80)
        self.assertLessEqual(duration, 90)
        self.assertTrue(transcript.exists(), "transcript.json must exist")
        words = json.loads(transcript.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(words), 15)
        self.assertIn("计划", words[0]["text"])
        self.assertIn("小红心", words[-1]["text"])
        self.assertTrue(all(word["end"] > word["start"] for word in words))
        self.assertLessEqual(words[-1]["end"], duration + 0.2)


if __name__ == "__main__":
    unittest.main()
