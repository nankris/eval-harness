# Original task suite

`suite.jsonl` contains 60 hand-authored tasks: 20 each of math, code, and digest.
`build_suite.py` is the readable, deterministic source. Rebuild with
`python3 tasks/build_suite.py` from the harness directory. Expected code test
outputs are literal, independently authored values, not reference-generated oracles.

Every task includes `id`, `category`, `difficulty`, `prompt`, and `reference`.
Math additionally has a numeric answer and tolerances. Code has a function name,
signature, docstring, exactly two public examples, at least five hidden cases,
and an input-preservation flag. Digest has 4–8 fictional news items plus explicit
human-readable and machine-readable constraints. No network or downloaded dataset
is involved. References and hidden tests must remain private to verifiers/judge
reference conditions: use `harness.build_messages`, not the whole task as a prompt.

Hardcoded-public-example negative controls are tested for all 20 code tasks and
fail hidden grading, enabling later deterministic later experiments adversarial construction.
Digest references are JSON strings, code references are fenced complete functions,
and math references include reasoning followed by an `Answer:` line.
