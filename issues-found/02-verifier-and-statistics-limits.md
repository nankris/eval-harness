# Known verifier and statistical limits

1. Code runs in a subprocess with a fresh working directory, clean environment,
   fresh namespace per test, process-group termination, and resource limits.
   This is not a hostile-code security sandbox: filesystem access and Python
   introspection are not blocked. Later Exp3 fixtures must remain benign bug or
   public-test-hardcoding variants, or use a stronger OS sandbox.
2. Finite hidden cases cannot prove correctness. All 20 public-only cheats are
   rejected in unit tests, but a different overfit implementation may still pass.
3. Math verifies the extracted final numeric value only. A wrong derivation with
   the correct final number can pass; grading is not a reasoning-truth guarantee.
4. Digest grading is lexical and format-based. It does not verify all semantic
   claims against source items. Invalid JSON can earn partial credit for not
   mentioning forbidden terms, but cannot fully pass. This check-fraction scoring
   rule is explicit and tested; do not interpret partial credit as summary quality.
5. Repeated outputs for a task are dependent. Pooled Wilson CIs are descriptive;
   analysis also saves per-repeat intervals. Score bootstrap samples whole tasks
   with their repeats. K=1 flip rates are N/A, never reported as observed stability.
6. A handcrafted 60-task suite limits generalizability. Difficulty labels remain
   uncalibrated until full runs; no full runs were launched during Phase 1.
