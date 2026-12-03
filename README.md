# Exp1: a small evaluation harness you can audit

Phase 1 implements an original 60-task suite (20 math, 20 Python, 20 constrained
news digests), deterministic verifiers, cached local inference, and analysis.
Every task includes its correct `reference` answer for later Exp3 use. No Exp2 or
Exp3 runs are implemented or launched here.

The point is to retain reproducible evidence: raw responses, usage, server timings,
latency, parameters, hidden-test results, and variation across repeated attempts.
The benchmark is hand-authored and intentionally mixes easy, medium, and hard
contracts; difficulty tags are judgments, not calibrated performance estimates.

## Files

- `tasks/suite.jsonl`: the full benchmark, including references, numeric answers,
  public examples, hidden expected outputs, and digest constraints.
- `tasks/build_suite.py`: readable hand-authored source; regenerates identical JSONL.
- `harness/tasks.py`: public-only prompt builder and balanced category selection.
- `harness/verifiers.py`, `harness/code_worker.py`: grading and isolated Python execution.
- `harness/client.py`: configurable OpenAI-compatible client, retries and JSONL cache.
- `harness/results.py`, `harness/stats.py`: artifact writing and statistical helpers.
- `run.py`: resumable inference and grading; `analyze_exp1.py`: CSV/JSON and PNG output.
- `validate_references.py`, `tests/`: exhaustive references, negative controls,
  verifier constraints, execution timeout, cache behavior, and analysis tests.
- `results/`, `charts/`, `issues-found/`: evidence, figures, and documented limitations.

Python 3.13 is available as `python3` on this host (`python` is absent). Dependencies
are `requests` and `matplotlib`; both are already installed. `requirements.txt`
records minimal compatible versions. No API keys or environment credentials are
needed or read. Defaults connect only to 127.0.0.1.

## Offline validation

From `/workspace/experiments/eval-harness`:

```bash
python3 -m unittest discover -s tests -v
python3 validate_references.py
```

Validation: **60/60 references pass 100% of checks**, including both public
examples and all hidden cases for every code task. All 60 obviously wrong answers
fail. Each code task's public-example-only implementation passes its public tests
and fails hidden tests. The 18 test methods also exercise targeted mutations of
every digest constraint type, numeric tolerance, timeouts, input preservation,
cache recovery/retries, Wilson intervals, clustered bootstrap and repeat metrics.
Reference evidence is in `results/reference-validation.json`.

## Launch full Exp1 (not run during implementation)

Run sequentially to avoid CPU contention. These commands use a fresh cache separate
from smoke measurements. They request 480 observations in total: 360 sampled and
120 greedy. Re-running these exact commands resumes from cache.

```bash
cd /workspace/experiments/eval-harness
python3 run.py --model cheap --repeats 3 --temperature 0.7 --cache results/exp1-cache.jsonl --output-dir results/exp1-cheap-sampled
python3 run.py --model strong --repeats 3 --temperature 0.7 --cache results/exp1-cache.jsonl --output-dir results/exp1-strong-sampled
python3 run.py --model cheap --repeats 1 --temperature 0 --cache results/exp1-cache.jsonl --output-dir results/exp1-cheap-greedy
python3 run.py --model strong --repeats 1 --temperature 0 --cache results/exp1-cache.jsonl --output-dir results/exp1-strong-greedy
python3 analyze_exp1.py results/exp1-cheap-sampled results/exp1-strong-sampled results/exp1-cheap-greedy results/exp1-strong-greedy
```

The default seed is 20261109, incremented for each repeat. Temperature is part of
the cache key, so greedy and sampled calls remain separate. Generation caps are
400/600/500 tokens for math/code/digest. Requests time out after 300 seconds and
retry twice for connection errors, invalid responses, HTTP 408/429/5xx. Terminal
errors stop the run rather than being silently scored as incorrect answers.

`--base-url` and `--model-name` override either backend for later use on another
OpenAI-compatible server. The `--model` value remains the experiment label. Cheap
requests send `chat_template_kwargs: {enable_thinking: false}`. All verifiers strip
thinking spans. An unfinished thinking span is discarded rather than graded.

`--categories math code digest` selects categories. `--limit 3` interleaves tasks
and selects `math_01`, `code_01`, `digest_01`; `--repeats` still controls how many
attempts are made per selected task. For a three-call smoke run specify repeats 1.

## Smoke evidence

Only these model-inference smoke commands were launched (then replayed from cache):

```bash
python3 run.py --model cheap --repeats 1 --temperature 0.7 --limit 3 --output-dir results/smoke-cheap
python3 run.py --model strong --repeats 1 --temperature 0.7 --limit 3 --output-dir results/smoke-strong
python3 analyze_exp1.py results/smoke-cheap results/smoke-strong --include-smoke --output-dir results/smoke-analysis --charts-dir charts/smoke
```

| Model | Math | Code | Digest | Passes | Mean score |
|---|---:|---:|---:|---:|---:|
| cheap | 1.000 | 0.500 | 0.0833 | 1/3 | 0.5278 |
| strong | 1.000 | 1.000 | 0.9167 | 2/3 | 0.9722 |

Six unique model calls, no retries, no full runs. The cache-only replay validated
resume behavior and regraded the same outputs after adding input-preservation
checking to the code contract. Initial manifests are retained for provenance;
prompts and model requests did not change. `cache_hit` is now true on replayed
rows; raw cached records retain the original measured latency and response.
The runs initially overlapped on CPU; their latency measurements are unsuitable
for comparing model speed. The three easy smoke tasks do not calibrate the suite.

## Analysis and result formats

Each run contains `manifest.json`, `results.csv`, `results.json`, and one raw JSON
response per task/repeat. Rows include all required identifiers, pass/score,
latency, token counts, public-test status, raw path, complete usage and timings,
seed, temperature, finish reason, cache key, and check-level grading evidence.
Non-code public-test status is null. Missing token usage remains null, never zero.
Absolute raw paths are appropriate to this workspace; relocate them if moving data.

`results/cache.jsonl` stores requests and complete responses. Its SHA-256 keys cover
base URL, actual model name, messages and generation parameters. Successful calls
are flushed and fsynced before grading, so interruption after inference can resume.
An incomplete trailing cache line is repaired; interior corruption raises an error.
Use one writer per cache, or separate `--cache` paths for concurrent processes.
Do not replace a server's model weights under an unchanged model name while reusing
its cache. Result files are atomically replaced independently; analysis rejects an
unfinished manifest or missing/duplicate task-repeat rows.

Analysis accepts explicit run directories and refuses smoke results unless
`--include-smoke` is present. Sampled and greedy temperatures are never pooled.
It writes summary, per-repeat, per-task flip, and per-task cost tables (CSV and
JSON), plus methodology JSON. Figures are 1600 pixels wide: category pass rates,
flip heatmap, latency/token distributions, and a rendered headline table.

- Pass rates use 95% Wilson intervals. Pooled repeats of a task are correlated;
  pooled Wilson intervals are descriptive. Per-repeat intervals are also saved.
- Mean-score intervals use a seeded percentile bootstrap over **tasks**, retaining
  each task's repeats as a cluster (2000 draws; seed 731).
- The noise band is min/max overall mean score across repeats. Flip rate is the
  proportion of tasks whose pass/fail changes at least once; K=1 is unavailable.
- Cache hits keep original inference latency/tokens. Wall-clock latency includes
  retries/backoff if any; the raw record also stores successful-attempt latency.

## Verifier contracts and caveats

Math uses the last `Answer:` line's last number, otherwise the last number in the
response, with absolute tolerance 1e-6 and relative tolerance 1e-9. This checks a
numeric conclusion, not the reasoning or resistance to answer injection.

Code extracts the first Python/unlabelled code block, or accepts plain source.
It executes fresh namespaces per case in a temporary working directory with a
5-second **whole-task** timeout, 5 CPU seconds, and a 256 MiB address-space limit.
It grades the fraction of hidden tests passed and reports public checks separately.
Input preservation is checked when the task requires it. A worker failure/timeout
scores zero; no partial test results are recovered from a terminated worker.
Subprocess isolation and resource limits **are not a security sandbox**. Do not
use this executor for hostile submissions or adversarial code that tries to escape
or introspect the worker. Such evaluation needs OS/container isolation.

Digest checks enforce strict JSON (no fences, extra text, duplicate keys or NaN),
exact keys, nonempty strings, title length/prefix, bullet count, whitespace word
limits, required/forbidden whole terms, and ordered mentions. Required terms belong
in bullets; exclusions apply to title and bullets. Partial score counts satisfied
checks, including an exclusion check that may pass on invalid JSON. Full pass
always requires valid JSON and every other check. These are lexical constraints,
not tests of factual entailment, editorial quality, or prompt-injection resistance.
Exp2 runtime-available digest checks are explicitly exported as `valid_json` and
`bullet_count`; hidden code tests must not be used to decide escalation.

## Full results placeholder

Not run. Add full-run findings, repeat variability and chart commentary here after
the owner launches the protocol. Do not infer population quality from smoke data.

See [issues-found/README.md](issues-found/README.md) for observations and limitations.

## Findings (full run, Nov 10 2026)

480 graded answers (60 tasks x [1 greedy + 3 sampled at T=0.7] x 2 models), all deterministic verifiers. Greedy: Qwen3-0.6B 21.7% [13.1, 33.6], Qwen3-4B-Instruct-2507 73.3% [61.0, 82.9]. Sampled repeats: cheap 23.3/15.0/30.0% (15.0 pp spread, 36.7% of tasks flip verdict), strong 78.3/78.3/70.0% (8.3 pp spread, 21.7% flip; strong code alone swings 15 pp). Task-clustered bootstrap half-widths: 7.8 pp (cheap), 9.4 pp (strong), so the smallest single-run change I'd trust on this suite is ~15.6 pp (cheap) / ~18.9 pp (strong). Strict pass vs partial credit diverge: strong greedy digest passes 55% (11/20) but averages 96.4% of constraints. Results: `results/exp1-full`, charts: `charts/exp1-full`, blog draft: `blog/DRAFT.md`.

## Write-up

A write-up is intended for [Tech in General](https://nandigamharikrishna.substack.com).
