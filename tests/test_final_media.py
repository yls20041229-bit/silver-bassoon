import json
import re
import subprocess
import unittest
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
FINAL = PROJECT / "output" / "europe-tour-final.mp4"


class FinalMediaTests(unittest.TestCase):
    def test_final_media_contract_and_loudness(self):
        self.assertTrue(FINAL.exists(), "final MP4 must exist")
        probe = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
                "-of", "json", str(FINAL),
            ],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        media = json.loads(probe.stdout)
        video = next(stream for stream in media["streams"] if stream["codec_type"] == "video")
        audio = next(stream for stream in media["streams"] if stream["codec_type"] == "audio")
        self.assertEqual(("h264", 1080, 1920, "30/1"), (video["codec_name"], video["width"], video["height"], video["r_frame_rate"]))
        self.assertEqual(("aac", "48000", 2), (audio["codec_name"], audio["sample_rate"], audio["channels"]))
        self.assertAlmostEqual(86, float(media["format"]["duration"]), delta=0.1)

        loudness = subprocess.run(
            ["ffmpeg", "-hide_banner", "-i", str(FINAL), "-filter_complex", "ebur128=peak=true", "-f", "null", "NUL"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        self.assertEqual(0, loudness.returncode)
        integrated = [float(value) for value in re.findall(r"I:\s*(-?\d+\.\d) LUFS", loudness.stderr)][-1]
        peak = [float(value) for value in re.findall(r"Peak:\s*(-?\d+\.\d) dBFS", loudness.stderr)][-1]
        self.assertGreaterEqual(integrated, -18)
        self.assertLessEqual(integrated, -14)
        self.assertLessEqual(peak, -1)


if __name__ == "__main__":
    unittest.main()
