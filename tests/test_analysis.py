"""Synthetic multi-repeat analysis tests: no inference calls."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from analyze_exp1 import read_runs, summarize
from harness.tasks import ROOT


class AnalysisTests(unittest.TestCase):
    def rows(self):
        rows=[]
        for repeat, scores in enumerate([(0,1),(1,1),(0,1)]):
            for tid,score in zip(['a','b'],scores):
                rows.append(dict(id=tid,repeat=repeat,score=score,**{'pass':bool(score)},
                    latency_s=2,prompt_tokens=10,completion_tokens=20,model='cheap',
                    model_name='fake',base_url='http://127.0.0.1',temperature=.7,seed=repeat,run_id='test'))
        return rows

    def test_noise_band_and_flip_rate(self):
        result=summarize(self.rows(),100)
        self.assertEqual(result['n_tasks'],2)
        self.assertEqual(result['n_observations'],6)
        self.assertEqual(result['repeat_score_min'],.5)
        self.assertEqual(result['repeat_score_max'],1)
        self.assertEqual(result['task_flip_rate'],.5)
        self.assertAlmostEqual(result['pass_rate'],4/6)
        self.assertIsNone(summarize(self.rows()[:2],100)['task_flip_rate'])

    def test_smoke_incomplete_and_duplicate_guards(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'.scratch') as directory:
            path=Path(directory)
            manifest=dict(smoke=True,complete=True,expected_rows=6,
                config=dict(task_ids=['a','b'],repeats=3,suite_hash='test'))
            (path/'manifest.json').write_text(json.dumps(manifest))
            (path/'results.json').write_text(json.dumps(self.rows()))
            with self.assertRaisesRegex(ValueError,'smoke'):
                read_runs([path])
            self.assertEqual(len(read_runs([path],True)),6)
            with self.assertRaisesRegex(ValueError,'Duplicate inference'):
                read_runs([path,path],True)
            (path/'results.json').write_text(json.dumps(self.rows()[:-1]))
            with self.assertRaisesRegex(ValueError,'incomplete'):
                read_runs([path],True)


if __name__=='__main__':
    unittest.main()
