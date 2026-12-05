# An auditable local model evaluation harness

A small evaluation harness tests local language models on math, Python, and constrained digest tasks, retaining responses and deterministic grades for analysis.

**Write-up:** *The Same Model Scored 15% and 30% on the Same Eval* (draft, not yet published) on [Tech in General](https://nandigamharikrishna.substack.com). The [draft](blog/DRAFT.md) describes the experiment in detail.

## Question

How much do model scores change across sampled runs on the same tasks, and how does strict pass rate differ from partial credit?

## Setup

The original, hand-authored suite contains 60 tasks: 20 each for math, Python, and fictional news digests ([tasks/README.md](tasks/README.md)). Qwen3-0.6B Q8_0 and Qwen3-4B-Instruct-2507 Q4_K_M ran with llama.cpp on a shared 8-core, 16 GB CPU machine. Each model had one greedy run at temperature 0 and three sampled repeats at temperature 0.7 with consecutive seeds, for 480 graded answers. These settings and hardware are recorded in [the draft](blog/DRAFT.md); run configurations and responses are under `results/`.

## Results

Strict pass counts and rates below are from [results/eval-full/summary.csv](results/eval-full/summary.csv); sampled repeat rates are from [results/eval-full/noise-floor.csv](results/eval-full/noise-floor.csv). Percentages here are also reported in [the draft](blog/DRAFT.md).

| Model | Greedy passes | Greedy pass rate | Sampled repeat pass rates |
|---|---:|---:|---|
| Qwen3-0.6B | 13/60 | 21.7% | 23.3%, 15.0%, 30.0% |
| Qwen3-4B-Instruct-2507 | 44/60 | 73.3% | 78.3%, 78.3%, 70.0% |

## Reproduce

From a fresh clone, install Python dependencies and run the offline tests and reference checks:

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -v
python3 validate_references.py
```

Rebuild the tables and charts from committed graded observations on CPU, without model inference (use new output directories to preserve the committed analysis):

```bash
python3 analyze_eval.py results/eval-cheap-greedy results/eval-strong-greedy results/eval-cheap-sampled results/eval-strong-sampled --output-dir rebuilt-analysis --charts-dir rebuilt-charts
```

For new inference, start an OpenAI-compatible local server for each model and supply its actual model identifier. The following runs a small smoke selection; it requires an external inference server and model weights, and may use a GPU depending on the server configuration. No paid API is needed for a local server. Model acquisition and server installation are separate prerequisites; consult the model cards and llama.cpp documentation. Replace the model identifier with the one configured on your server:

```bash
python3 run.py --model cheap --base-url http://127.0.0.1:8081/v1 --model-name YOUR_SERVER_MODEL_ID --repeats 1 --temperature 0.7 --limit 3 --cache local-cache.jsonl --output-dir local-smoke
python3 analyze_eval.py local-smoke --include-smoke --output-dir local-analysis --charts-dir local-charts
```

`python3 run.py --help` describes the full-run options. Use separate caches for concurrent writers. Cached responses preserve original inference timings. The client does not implement API authentication, so a paid endpoint requiring credentials is not supported directly.

## Repository layout

- `tasks/`: task definitions and suite builder.
- `harness/`, `run.py`: prompting, inference, caching, grading, and result writing.
- `analyze_eval.py`: tables, statistical summaries, and charts.
- `results/`, `charts/`: recorded observations and analyses.
- `tests/`, `validate_references.py`: offline checks.
- `blog/DRAFT.md`: write-up draft.

## Licences

Code is under the [MIT licence](LICENSE). The model cards for [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B) and [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) state Apache-2.0; check the specific quantized distributions and their terms before use. The task suite is original and included in this repository; no external dataset was used. Model weights and external inference software are not redistributed.

## Caveats

The suite is small, hand-authored, and not representative of general model performance. There is one greedy observation per task and three sampled repeats; sampled and greedy decoding are different operating points. Repeat observations are correlated, and pooled Wilson intervals are descriptive. Sampling seeds do not guarantee identical outputs across server builds and hardware. CPU contention and restarts make recorded latency unsuitable for clean speed comparisons.

Math checks the final number rather than reasoning; code tests are finite; digest checks are lexical and do not establish factual accuracy. Partial credit is not a measure of overall summary quality. The code executor uses subprocess resource limits but is not a security sandbox for hostile submissions. Future routing and judge comparisons discussed in the draft are not part of this experiment.
