# Issues found during Phase 1

- [01-smoke-observations.md](01-smoke-observations.md): real model errors and CPU
  timing variability. Six unique calls only; no full-run claims.
- [02-verifier-and-statistics-limits.md](02-verifier-and-statistics-limits.md):
  execution containment, lexical grading, finite hidden coverage and dependent CIs.
- [03-engineering-notes.md](03-engineering-notes.md): interpreter name, cache writer
  constraint, mutation-contract correction, and cached smoke replay provenance.

No unresolved blocker to the full Exp1 protocol. Validation: 60/60 references,
60/60 obvious negative controls rejected, all 20 public-only code cheats rejected,
and 18 test methods pass. Full benchmark results remain unmeasured.
- [04-infrastructure-and-access.md](04-infrastructure-and-access.md)
