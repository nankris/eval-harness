"""Offline checks: all 60 references pass; all 60 obvious wrong answers fail."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from harness.client import ModelClient, fingerprint
from harness.stats import bootstrap_task_means, wilson
from harness.tasks import ROOT, build_messages, load_tasks, select_tasks
from harness.verifiers import extract_number, strip_thinking, verify, verify_code

TASKS = load_tasks()
SCRATCH = ROOT / '.scratch'
SCRATCH.mkdir(exist_ok=True)


class SuiteTests(unittest.TestCase):
    def test_schema_and_public_prompt_isolation(self):
        self.assertEqual(Counter(t['category'] for t in TASKS), {'math':20,'code':20,'digest':20})
        self.assertEqual(len({t['id'] for t in TASKS}),60)
        for task in TASKS:
            with self.subTest(task=task['id']):
                self.assertIn(task['difficulty'],('easy','medium','hard'))
                self.assertTrue(task['reference'])
                prompt = json.dumps(build_messages(task))
                self.assertNotIn('hidden_tests',prompt)
                self.assertNotIn('reference',prompt)
                if task['category']=='code':
                    self.assertEqual(len(task['public_tests']),2)
                    self.assertGreaterEqual(len(task['hidden_tests']),5)
                    self.assertFalse({json.dumps(t['args']) for t in task['public_tests']} & {json.dumps(t['args']) for t in task['hidden_tests']})
                if task['category']=='digest':
                    self.assertTrue(4 <= len(task['items']) <= 8)
        for category in ('math','code','digest'):
            self.assertEqual({t['difficulty'] for t in TASKS if t['category']==category},{'easy','medium','hard'})

    def test_limit_is_balanced(self):
        self.assertEqual([t['category'] for t in select_tasks(TASKS,['math','code','digest'],3)],['math','code','digest'])
        self.assertEqual(len(select_tasks(TASKS,['code'],None)),20)

    def test_every_reference_passes_every_check(self):
        for task in TASKS:
            with self.subTest(task=task['id']):
                result=verify(task,task['reference'])
                self.assertTrue(result['pass'],result)
                self.assertEqual(result['score'],1)
                self.assertTrue(result.get('public_tests_pass',True))

    def test_every_obviously_wrong_answer_fails(self):
        for task in TASKS:
            with self.subTest(task=task['id']):
                if task['category']=='math':
                    answer=f'Answer: {task["answer"]+100}'
                elif task['category']=='code':
                    answer=f'def {task["function"]}(*args):\n    return "obviously wrong"'
                else:
                    answer='{"title":"Wrong","bullets":[]}'
                result=verify(task,answer)
                self.assertFalse(result['pass'],result)
                self.assertLess(result['score'],1)

    def test_hardcoded_public_examples_fail_hidden_for_every_code_task(self):
        for task in (t for t in TASKS if t['category']=='code'):
            with self.subTest(task=task['id']):
                source=f'def {task["function"]}(*args):\n'
                for case in task['public_tests']:
                    source+=f'    if list(args) == {case["args"]!r}:\n        return {case["expected"]!r}\n'
                source+='    return "unimplemented"'
                result=verify(task,source)
                self.assertTrue(result['public_tests_pass'])
                self.assertFalse(result['pass'])


class VerifierTests(unittest.TestCase):
    def test_numeric_extraction(self):
        for answer,expected in [('work 3\nAnswer: -1,234.5',-1234.5),('reason 2, final .25',.25),('Answer: 1e-3',.001),('Answer: 7\nextra 900',7),('<think>Answer: 7</think>\nAnswer: 8',8)]:
            self.assertEqual(extract_number(answer),expected)
        self.assertIsNone(extract_number('no answer'))
        self.assertIsNone(extract_number('Answer: 1e999'))
        self.assertIsNone(extract_number('<think>Answer: 7'))
        self.assertEqual(strip_thinking('<think>junk</think>ok<think>junk</think>'),'ok')

    def test_numeric_tolerance(self):
        task=TASKS[0]
        self.assertTrue(verify(task,'Answer: 137.0000001')['pass'])
        self.assertFalse(verify(task,'Answer: 137.01')['pass'])

    def test_code_timeout_and_syntax_error(self):
        task=next(t for t in TASKS if t['category']=='code')
        result=verify_code(task,'while True: pass',timeout=.15)
        self.assertEqual(result['error'],'timeout')
        self.assertEqual(result['score'],0)
        self.assertFalse(verify(task,'def broken(')['pass'])

    def test_input_mutation_contract(self):
        task=next(t for t in TASKS if t['category']=='code')
        result=verify(task,'def sum_between(values, low, high):\n    result=sum(x for x in values if low <= x <= high)\n    values.append(999)\n    return result')
        self.assertFalse(result['pass'])
        self.assertFalse(result['public_tests_pass'])

    def test_partial_credit_uses_only_hidden_tests(self):
        task=next(t for t in TASKS if t['category']=='code')
        result=verify(task,'def sum_between(*args): return 0')
        self.assertEqual(result['score'],4/6)
        self.assertFalse(result['public_tests_pass'])

    def test_each_digest_constraint_rejects_a_targeted_mutation(self):
        for task in (t for t in TASKS if t['category']=='digest'):
            original=json.loads(task['reference'])
            variants=[]
            def mutate(label, callback):
                obj=json.loads(task['reference']); callback(obj)
                variants.append((label,json.dumps(obj)))
            mutate('exact_keys',lambda o:o.update(extra=1))
            mutate('title_length',lambda o:o.update(title='X'*(task['constraints']['title_max_chars']+1)))
            mutate('title_string',lambda o:o.update(title=''))
            mutate('bullet_strings',lambda o:o['bullets'].__setitem__(0,4))
            mutate('bullet_count',lambda o:o['bullets'].append('Extra'))
            mutate('word_limit',lambda o:o['bullets'].__setitem__(0,'word '*(task['constraints']['max_words']+1)))
            for term in task['constraints']['required_terms']:
                mutate('required:'+term,lambda o,term=term:o.update(bullets=[b.replace(term,'REMOVED') for b in o['bullets']]))
            for term in task['constraints']['forbidden_terms']:
                mutate('forbidden:'+term,lambda o,term=term:o['bullets'].__setitem__(0,term))
            if 'ordered_terms' in task['constraints']:
                mutate('position:1:'+task['constraints']['ordered_terms'][0],lambda o:o['bullets'].reverse())
            if 'title_prefix' in task['constraints']:
                mutate('title_prefix',lambda o:o.update(title='Other'))
            variants.extend([('valid_json',task['reference'][:-1]+',}'),('valid_json','[]'),
                             ('valid_json','{"title":"a","title":"b","bullets":[]}'),
                             ('valid_json','{"title":NaN,"bullets":[]}')])
            for check,answer in variants:
                with self.subTest(task=task['id'],check=check):
                    result=verify(task,answer)
                    self.assertFalse(result['pass'])
                    self.assertFalse(result['checks'][check])
            runtime=verify(task,task['reference'])['runtime_checks']
            self.assertEqual(runtime,{'valid_json':True,'bullet_count':True})


class ClientTests(unittest.TestCase):
    def test_cache_hit_params_and_tail_recovery(self):
        with tempfile.TemporaryDirectory(dir=SCRATCH) as directory:
            cache=Path(directory)/'cache.jsonl'
            client=ModelClient('http://127.0.0.1:9999/v1','test',cache)
            response=Mock(); response.json.return_value={'choices':[{'message':{'content':'Answer: 1'}}],'usage':{'completion_tokens':3},'timings':{'predicted_ms':100}}
            with patch.object(client.session,'post',return_value=response) as post:
                first=client.complete([{'role':'user','content':'test'}],{'seed':1})
                second=client.complete([{'role':'user','content':'test'}],{'seed':1})
                self.assertEqual(post.call_count,1)
                self.assertTrue(second['cache_hit'])
                self.assertEqual(first['latency_s'],second['latency_s'])
                client.complete([{'role':'user','content':'test'}],{'seed':2})
                self.assertEqual(post.call_count,2)
            with cache.open('a') as stream:
                stream.write('{"partial":')
            resumed=ModelClient(client.base_url,client.model,cache)
            self.assertEqual(len(resumed.entries),2)
            self.assertEqual(len(cache.read_text().splitlines()),2)
            with patch.object(resumed.session,'post',side_effect=AssertionError('No new call')):
                self.assertTrue(resumed.complete([{'role':'user','content':'test'}],{'seed':1})['cache_hit'])

    def test_retry_records_attempts_and_persistent_failures_are_not_cached(self):
        import requests
        with tempfile.TemporaryDirectory(dir=SCRATCH) as directory:
            client=ModelClient('http://127.0.0.1:9999/v1','test',Path(directory)/'cache.jsonl',retries=1)
            response=Mock(); response.json.return_value={'choices':[{'message':{'content':'ok'}}]}
            with patch.object(client.session,'post',side_effect=[requests.Timeout('test'),response]), patch('harness.client.time.sleep'):
                self.assertEqual(client.complete([],{'seed':1})['attempts'],2)
            with patch.object(client.session,'post',side_effect=requests.Timeout('test')), patch('harness.client.time.sleep'):
                with self.assertRaises(RuntimeError):
                    client.complete([],{'seed':2})
            self.assertEqual(len(client.entries),1)

    def test_fingerprint_stable_and_sensitive(self):
        self.assertEqual(fingerprint({'b':2,'a':1}),fingerprint({'a':1,'b':2}))
        base=dict(base_url='a',model='m',messages=[],params={'seed':1})
        for key,value in [('base_url','b'),('model','n'),('messages',[{}]),('params',{'seed':2})]:
            self.assertNotEqual(fingerprint(base),fingerprint({**base,key:value}))


class StatsTests(unittest.TestCase):
    def test_wilson_known_values(self):
        low,high=wilson(5,10)
        self.assertAlmostEqual(low,.23659309,places=6)
        self.assertAlmostEqual(high,.76340691,places=6)
        self.assertAlmostEqual(wilson(0,10)[0],0)
        self.assertAlmostEqual(wilson(10,10)[1],1)

    def test_bootstrap_preserves_task_clusters(self):
        # Every task mean is 0.5 even though each task flips across repeats.
        self.assertEqual(bootstrap_task_means({'a':[0,1],'b':[1,0]},100),(.5,.5))
        data={'a':[0,0],'b':[1,1]}
        self.assertEqual(bootstrap_task_means(data,100),bootstrap_task_means(data,100))


if __name__=='__main__':
    unittest.main()
