# Smoke observations (2026-11-09 environment date)

Both backends received only `math_01`, `code_01`, and `digest_01`, one repeat at
T=0.7, seed 20261109, via `--limit 3`. Six successful unique calls; no retries.

| Model/task | Pass | Score | Original wall seconds | Prompt/completion tokens |
|---|---|---:|---:|---:|
| cheap/math_01 | yes | 1 | 0.76 | 75/36 |
| cheap/code_01 | no | 0.5 | 6.47 | 147/46 |
| cheap/digest_01 | no | 0.0833 | 70.91 | 227/66 |
| strong/math_01 | yes | 1 | 79.81 | 71/64 |
| strong/code_01 | yes | 1 | 16.25 | 143/196 |
| strong/digest_01 | no | 0.9167 | 6.30 | 223/65 |

Cheap code summed all values instead of filtering the range. The two public
examples happened to pass, but three of six hidden cases failed. Cheap digest
used Markdown fences despite the strict JSON instruction; it also misplaced
required terms in the title and made the title too long. The strict parser
correctly rejects the fences. Strong digest's first bullet has 15 words, exceeding
the 12-word cap; other checks pass. All completions ended with `finish_reason=stop`.

The servers were tested concurrently. Their measured generation speeds varied
substantially, including about 0.84 tokens/s for strong math and 0.94 tokens/s for
cheap digest. CPU contention is plausible, but not established as the sole cause.
Do not compare speed from this smoke sample. The documented full-run commands are
sequential and use a separate cache so these timings do not enter full results.

Evidence: `../results/smoke-{cheap,strong}/results.json`, their `raw/` files,
`../results/cache.jsonl`, `../results/smoke-analysis/`, and `../charts/smoke/`.
The sample has only three easy tasks per model and cannot establish overall quality
or repeat variation. No extra calls were made to investigate the timing anomaly.
