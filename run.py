#!/usr/bin/env python3
"""Run a balanced subset or full suite; interrupted runs resume through cache."""
import argparse
from datetime import datetime, timezone
from pathlib import Path

from harness.client import DEFAULT_BACKENDS, ModelClient, fingerprint
from harness.results import write_json, write_results
from harness.tasks import CATEGORIES, ROOT, build_messages, load_tasks, select_tasks
from harness.verifiers import strip_thinking, verify


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', choices=DEFAULT_BACKENDS, required=True)
    parser.add_argument('--base-url', help='Override the selected backend URL')
    parser.add_argument('--model-name', help='Override the wire model identifier')
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--temperature', type=float, default=0.7)
    parser.add_argument('--seed', type=int, default=20261109)
    parser.add_argument('--limit', type=int)
    parser.add_argument('--categories', nargs='+', choices=CATEGORIES, default=list(CATEGORIES))
    parser.add_argument('--cache', type=Path, default=ROOT / 'results' / 'cache.jsonl')
    parser.add_argument('--output-dir', type=Path)
    parser.add_argument('--tasks', type=Path)
    parser.add_argument('--timeout', type=float, default=300)
    parser.add_argument('--retries', type=int, default=2)
    args = parser.parse_args()
    if args.repeats < 1 or args.temperature < 0 or (args.limit is not None and args.limit < 1) or args.timeout <= 0 or args.retries < 0:
        parser.error('repeats/limit/timeout must be positive; temperature/retries must be nonnegative')
    categories = list(dict.fromkeys(args.categories))
    tasks = select_tasks(load_tasks(args.tasks), categories, args.limit)
    if not tasks:
        parser.error('No selected tasks')
    backend = {**DEFAULT_BACKENDS[args.model]}
    if args.base_url:
        backend['base_url'] = args.base_url
    if not args.model_name:
        parser.error('--model-name must match the identifier configured on your inference server')
    backend['model'] = args.model_name
    config = dict(model=args.model, backend=backend, repeats=args.repeats,
        temperature=args.temperature, seed=args.seed, task_ids=[t['id'] for t in tasks],
        suite_hash=fingerprint(tasks), max_tokens={'math':400,'code':600,'digest':500})
    run_id = fingerprint(config)[:16]
    directory = (args.output_dir or ROOT / 'results' / f'{args.model}-t{args.temperature:g}-k{args.repeats}-{run_id}').resolve()
    manifest = dict(run_id=run_id, config=config, started_at=datetime.now(timezone.utc).isoformat(),
                    complete=False, expected_rows=len(tasks)*args.repeats, smoke=args.limit is not None)
    if (directory / 'manifest.json').exists():
        import json
        previous = json.loads((directory / 'manifest.json').read_text())
        if previous['run_id'] != run_id:
            parser.error('Output directory contains a different run; choose another directory')
    client = ModelClient(**backend, cache=args.cache, timeout=args.timeout, retries=args.retries)
    rows = []
    for repeat in range(args.repeats):
        for task in tasks:
            params = dict(temperature=args.temperature, seed=args.seed+repeat,
                          max_tokens=config['max_tokens'][task['category']])
            if args.model == 'cheap':
                params['chat_template_kwargs'] = {'enable_thinking': False}
            messages = build_messages(task)
            completion = client.complete(messages, params)
            raw_path = directory / 'raw' / f'{task["id"]}-r{repeat}.json'
            write_json(raw_path, completion)
            result = verify(task, strip_thinking(completion['output']))
            usage = completion['response'].get('usage', {})
            row = dict(id=task['id'], category=task['category'], difficulty=task['difficulty'],
                model=args.model, model_name=backend['model'], base_url=backend['base_url'], repeat=repeat,
                temperature=args.temperature, seed=args.seed+repeat, **{'pass':result['pass']},
                score=result['score'], latency_s=completion['latency_s'],
                prompt_tokens=usage.get('prompt_tokens'), completion_tokens=usage.get('completion_tokens'),
                public_tests_pass=result.get('public_tests_pass'), raw_output_path=str(raw_path.relative_to(ROOT)) if raw_path.is_relative_to(ROOT) else '<local path>/' + raw_path.name,
                cache_hit=completion['cache_hit'], cache_key=completion['key'],
                timings=completion['response'].get('timings', {}), usage=usage,
                finish_reason=completion['response']['choices'][0].get('finish_reason'),
                verifier_ms=result['verifier_ms'], verification=result, run_id=run_id)
            rows.append(row)
            write_results(directory, rows, manifest)
            print(f'[{len(rows)}/{manifest["expected_rows"]}] {args.model} {task["id"]} repeat={repeat} '
                  f'pass={result["pass"]} score={result["score"]:.3f} '
                  f'latency={row["latency_s"]:.2f}s cache={row["cache_hit"]}', flush=True)
    manifest['complete'] = True
    manifest['finished_at'] = datetime.now(timezone.utc).isoformat()
    write_results(directory, rows, manifest)
    print(f'Results: {directory}\nPassed {sum(r["pass"] for r in rows)}/{len(rows)}', flush=True)


if __name__ == '__main__':
    main()
