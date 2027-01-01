import json
import subprocess
import sys
import unittest
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from orchestrator.timeline import resolve_dynamic_timeline


class PipelineTests(unittest.TestCase):
    def test_episode_has_seven_scenes_dynamic_timing_and_30fps(self):
        episode = json.loads((ROOT / "data/episodes/ep01_merchant_privilege.json").read_text(encoding="utf-8"))
        self.assertEqual(len(episode["scenes"]), 7)
        self.assertEqual(episode.get("timing_mode"), "dynamic")
        self.assertEqual(episode["fps"], 30)
        self.assertEqual(episode["resolution"], [1920, 1080])
        for scene in episode["scenes"]:
            self.assertGreater(float(scene["duration_s"]), 0.0)
            self.assertGreaterEqual(len(scene["camera_shots"]), 6)

    def test_dynamic_timeline_solver_syncs_shots_and_dialogue(self):
        episode = json.loads((ROOT / "data/episodes/ep01_merchant_privilege.json").read_text(encoding="utf-8"))
        resolved, _ = resolve_dynamic_timeline(episode, None)
        self.assertEqual(resolved["timing_mode"], "dynamic")
        total = sum(s["duration_s"] for s in resolved["scenes"])
        self.assertAlmostEqual(total, resolved["duration_s"], places=2)
        for scene in resolved["scenes"]:
            shot_sum = sum(sh["duration_s"] for sh in scene["camera_shots"])
            self.assertAlmostEqual(shot_sum, scene["duration_s"], places=2)
            # No shot should drag on statically past 15s
            for sh in scene["camera_shots"]:
                self.assertLessEqual(sh["duration_s"], 15.0, f"Shot {scene['scene_id']}/{sh['id']} too long")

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
        total_lines = 0
        for scene in episode["scenes"]:
            for line in scene["dialogue"]:
                self.assertTrue(line["line_id"])
                self.assertTrue(line["text_bn"])
                self.assertTrue(line["text_en"])
                total_lines += 1
        self.assertGreaterEqual(total_lines, 40)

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

    def test_all_referenced_shot_plates_exist(self):
        episode = json.loads((ROOT / "data/episodes/ep01_merchant_privilege.json").read_text(encoding="utf-8"))
        shots_root = ROOT / "data/assets/cinematic_shots"
        for scene in episode["scenes"]:
            for shot in scene["camera_shots"]:
                plate = shot.get("plate")
                if plate and plate != "title_card":
                    self.assertTrue((shots_root / plate).exists(), f"Missing shot plate: {plate}")


if __name__ == "__main__":
    unittest.main()
