import json
import subprocess
import sys
import unittest
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


class PipelineTests(unittest.TestCase):
    def test_episode_has_seven_scenes_and_840_seconds(self):
        episode = json.loads((ROOT / "data/episodes/ep01_merchant_privilege.json").read_text(encoding="utf-8"))
        self.assertEqual(len(episode["scenes"]), 7)
        self.assertEqual(sum(s["duration_s"] for s in episode["scenes"]), 840)
        self.assertEqual(episode["fps"], 24)
        self.assertEqual(episode["resolution"], [1920, 1080])

    def test_validator_dry_run_clean(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "orchestrator/validate.py"), "--episode", "data/episodes/ep01_merchant_privilege.json"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["missing"], [])
        self.assertEqual(payload["warnings"], [])

    def test_all_dialogue_has_required_fields(self):
        episode = json.loads((ROOT / "data/episodes/ep01_merchant_privilege.json").read_text(encoding="utf-8"))
        for scene in episode["scenes"]:
            for line in scene["dialogue"]:
                self.assertTrue(line["line_id"])
                self.assertTrue(line["text_bn"])
                self.assertTrue(line["text_en"])

    def test_all_sfx_assets_exist_and_are_non_silent(self):
        episode = json.loads((ROOT / "data/episodes/ep01_merchant_privilege.json").read_text(encoding="utf-8"))
        sfx_dir = ROOT / "data/assets/audio_sfx"
        checked = set()
        for scene in episode["scenes"]:
            for sfx in scene.get("sfx", []):
                asset = sfx["asset"]
                if asset in checked:
                    continue
                checked.add(asset)
                wav_path = sfx_dir / f"{asset}.wav"
                self.assertTrue(wav_path.exists(), f"Missing SFX asset: {wav_path}")
                with wave.open(str(wav_path), "rb") as w:
                    samples = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
                self.assertGreater(float(np.max(np.abs(samples))), 0.05, f"SFX {asset} is unexpectedly silent")

    def test_cinematic_shot_plates_exist_for_all_scenes(self):
        episode = json.loads((ROOT / "data/episodes/ep01_merchant_privilege.json").read_text(encoding="utf-8"))
        shots_root = ROOT / "data/assets/cinematic_shots"
        for scene in episode["scenes"]:
            scene_dir = shots_root / scene["scene_id"]
            self.assertTrue(scene_dir.exists(), f"Missing cinematic shots dir: {scene_dir}")
            plates = list(scene_dir.glob("*.jpg")) + list(scene_dir.glob("*.png"))
            self.assertGreaterEqual(len(plates), 1, f"No shot plates found for {scene['scene_id']}")


if __name__ == "__main__":
    unittest.main()
