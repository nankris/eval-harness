# Engineering notes and resolved findings

- `python` is unavailable; `python3` works. Commands consistently use `python3`.
  Requests and matplotlib were already installed; no installation or external
  network access was needed. The cloud runtime status tool was unavailable;
  local `/v1/models` probes verified both configured servers directly.
- Cache files support one active writer. Run the protocol sequentially, or give
  concurrent processes separate cache paths. Original smoke processes appended
  six complete JSONL records; all six records were parsed and validated on replay.
- Review found that `sum_between` explicitly forbids input mutation. Added an
  explicit task metadata flag and worker checks, plus a test rejecting code that
  returns correct values while mutating input. All references still pass.
- The smoke prompts and generation parameters were unchanged by that metadata
  correction. All six cache keys were verified present before replay. Initial
  manifests were retained as `initial-manifest.json`; derived result files were
  rebuilt with the final suite hash and verifier. Replay made zero inference calls
  and produced identical scores, verifying cache resume and final grading.
- Cache latency is original inference time, not replay time. Full runs use a
  separate `exp1-cache.jsonl` to avoid importing concurrent smoke timings.
- Tail-truncated cache records are repaired; internal corruption raises an error.
  Timeout/failure calls are not cached as valid completions. Seeds are passed to
  the server, but bitwise reproducibility also depends on server/model builds and
  execution hardware. Do not swap weights under the same cached model identifier.
- Model-returned timings and usage are preserved in raw records and result rows.
  Omitted usage would remain null. A process killed after inference but before
  durable cache commit may require that call again; no remote API can guarantee
  exactly-once inference across that failure window.
