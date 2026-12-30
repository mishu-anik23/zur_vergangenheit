import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


class PipelineTests(unittest.TestCase):
    def test_episode_has_seven_scenes_and_840_seconds(self):
        episode=json.loads((ROOT/'data/episodes/ep01_merchant_privilege.json').read_text(encoding='utf-8'))
        self.assertEqual(len(episode['scenes']),7)
        self.assertEqual(sum(s['duration_s'] for s in episode['scenes']),840)

    def test_validator_dry_run(self):
        result=subprocess.run([sys.executable,str(ROOT/'orchestrator/validate.py'),'--episode','data/episodes/ep01_merchant_privilege.json'],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_all_dialogue_has_required_fields(self):
        episode=json.loads((ROOT/'data/episodes/ep01_merchant_privilege.json').read_text(encoding='utf-8'))
        for scene in episode['scenes']:
            for line in scene['dialogue']:
                self.assertTrue(line['line_id'])
                self.assertTrue(line['text_bn'])
                self.assertTrue(line['text_en'])


if __name__=='__main__':
    unittest.main()
