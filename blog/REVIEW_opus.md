# Editorial review: "The Same Model Scored 15% and 30% on the Same Eval"

Reviewer: Opus (technical editor pass for Towards AI). Reviewed 2026-11-10 against `results/exp1-*`, `results/exp1-full/*`, `README.md`, `issues-found/*`, `tasks/suite.jsonl`, `harness/*`, `tests/*` and `charts/exp1-full/*`. All headline numbers were recomputed independently from the four raw `results.csv` files with pandas. `PROGRESS.md` does not exist in the folder.

## Verdict: 8/10

This is a strong, honest hands-on piece and is already above the usual Towards AI bar. 35 of the 36 claims I checked match the data, and the 36th was a wrong file path (table below). It uses the right uncertainty tools (Wilson CIs, a task-clustered bootstrap, flip rate), it labels the pooled CIs as descriptive, and it separates strict pass from partial credit. Four things keep it from a 9: (1) the "trust threshold" mixes task-sampling uncertainty with run-to-run noise and is then applied to same-task prompt comparisons, where task variance mostly cancels; (2) the post never runs the one paired test that would make its thesis concrete. An exact McNemar test between two cheap-model repeats gives p = 0.049, so pure seed noise would pass a naive significance test. (3) There is no explicit Method/Setup block. Setup details are scattered across three sections. (4) The best illustration in the data is missing: cheap-model math swung by 35 pp (20% → 55%) across seeds. One factual error was fixed (a wrong output path in Reproduce).

## Claims vs data

| # | Claim | Draft says | Data says | File | Status |
|---|---|---|---|---|---|
| 1 | Cheap T=0.7 repeat with the fewest passes | 9/60 = 15% | 9/60 (repeat 1) | exp1-cheap-sampled/results.csv; exp1-full/repeat_summary.csv | OK |
| 2 | Cheap T=0.7 repeat with the most passes | 18/60 = 30% | 18/60 (repeat 2) | same | OK |
| 3 | Only the seed changed | seeds differ only | seeds 20261109/10/11, same model file, T=0.7, same task list | exp1-cheap-sampled/results.csv, manifest.json | OK |
| 4 | Task suite | 60 = 20 math/20 code/20 digest | 60 unique ids, 20 per category | tasks/suite.jsonl, results.csv | OK |
| 5 | Math example | 7×18+11 = 137 | math_01 answer 137 | tasks/suite.jsonl | OK |
| 6 | `sum_between` | 2 public, 6 hidden incl. empty list, repeated boundary, low>high | 2 public, 6 hidden; matches | tasks/suite.jsonl (code_01) | OK |
| 7 | Digest example | 3 bullets; Fjord, 4, Glint, Haven in order; exclude Indigo, Jade | digest_08 matches | tasks/suite.jsonl | OK |
| 8 | Math tolerances | abs 1e-6, rel 1e-9 | matches | harness/verifiers.py:39-43 | OK |
| 9 | Code sandbox limits | 5 s whole-task, 256 MiB | timeout=5.0; RLIMIT_AS 256 MiB | harness/verifiers.py:52, code_worker.py:13 | OK |
| 10 | `verify_math` snippet | as shown | Matches; the real code also returns `extracted_number=value` | harness/verifiers.py:39 | OK (simplified) |
| 11 | Reference validation | 60/60 refs pass; 60/60 wrong rejected; all public-only cheats fail | passed 60/60; README/issues confirm 60/60 negatives and 20/20 cheats | results/reference-validation.json, issues-found/README.md | OK |
| 12 | Unit tests | 18 test methods | 16 + 2 = 18 `def test_` | tests/*.py | OK |
| 13 | Total graded answers | 480 | 60+180+60+180 = 480 rows | four results.csv | OK |
| 14 | Models | Qwen3-0.6B Q8_0; Qwen3-4B-Instruct-2507 Q4_K_M | qwen3-0.6b-q8.gguf; qwen3-4b-2507-q4km.gguf | manifests | OK |
| 15 | Cheap greedy | 13/60, 21.7% [13.1, 33.6] | 13, [13.12, 33.62] | exp1-full/summary.csv; recomputed | OK |
| 16 | Strong greedy | 44/60, 73.3% [61.0, 82.9] | 44, [60.99, 82.87] | same | OK |
| 17 | Cheap greedy by category | math 25 / code 15 / digest 25 | 25 / 15 / 25 | summary.csv | OK |
| 18 | Strong greedy by category | 90 / 75 / 55 | 90 / 75 / 55 | summary.csv | OK |
| 19 | Cheap T=0.7 repeats | 23.3 / 15.0 / 30.0; spread 15 pp | 14/9/18 of 60; 15.0 | noise-floor.csv | OK |
| 20 | Cheap pooled | 41/180, 22.8%, Wilson 17.3–29.4 | 41; 17.26–29.44 | summary.csv | OK |
| 21 | Cheap cluster bootstrap | 15.0–30.6; half-width 7.8 | 15.0–30.57; 7.78 (seed 731, 2000 draws) | noise-floor.csv, methodology.json | OK |
| 22 | Strong repeats | 47/47/42 (78.3/78.3/70.0); spread 8.3 | same | repeat_summary.csv | OK |
| 23 | Strong pooled + bootstrap | 136/180, 75.6%; 66.1–85.0; half-width 9.4 | 136; 66.11–85.0; 9.44 | summary.csv, noise-floor.csv | OK |
| 24 | Strong greedy inside band | 73.3 in 66.1–85.0 | true (also inside the 70.0–78.3 repeat range) | — | OK, but compares T=0 to a T=0.7 band (see Stats) |
| 25 | Strong code across repeats | 15 pp, between 75% and 90% | 85 / 90 / 75 | repeat_summary.csv | OK |
| 26 | Cheap flips | 22/60 = 36.7%; math 55, code 20, digest 35 | 22; 55 / 20 / 35 | recomputed from results.csv; task_flips.csv | OK |
| 27 | Strong flips | 13/60 = 21.7%; math 10, code 25, digest 30 | 13; 10 / 25 / 30 | same | OK |
| 28 | Strong sampled digest mean score "stayed above 96%" | >96% | per-repeat 97.0 / 96.1 / 96.0; pooled 96.4 | repeat_summary.csv | OK (96.04% is a close margin) |
| 29 | Strong greedy digest | 11/20, Wilson 34.2–74.2; mean 96.4%, bootstrap 94.3–98.2 | 11; 34.21–74.18; 0.9637; 0.9427–0.9819 | summary.csv | OK |
| 30 | "failed the contract 45%" | 45% | 9/20 | summary.csv | OK |
| 31 | Trust threshold | cheap max(15.0, 15.6) = 15.6; strong max(8.3, 18.9) = 18.9 | 15.57; 18.89 | noise-floor.csv | OK |
| 32 | Box | 8-core, 16 GB; OOM kills; watchdog | stated identically | issues-found/04-infrastructure-and-access.md | OK (from author's notes; not independently verifiable) |
| 33 | Decode speed | ~7 → 2–3 tok/s | stated identically | issues-found/04 | OK (notes only) |
| 34 | Threads | 6+6 on 8 cores → ~3× worse; then 2 cheap / 5 strong | stated identically | issues-found/04 | OK (notes only); logs not checked |
| 35 | Cache resume | JSONL, flushed before grading; key = model+messages+params | README: flushed and fsynced; key also covers base URL | README.md, harness/client.py | OK (minor omission) |
| 36 | Reproduce: analysis output dir | `results/exp1-analysis-full` | Actual outputs are in `results/exp1-full`; `results/exp1-analysis-full` does not exist | results/ | **WRONG → fixed** |

Items found in the data that the draft does not mention:
- **Truncated generations.** 8 sampled/greedy answers hit the token cap (`finish_reason=length`): cheap-sampled 2, strong-greedy 1 (math_19), strong-sampled 5 (math_19 ×3, math_18, code_07). All were scored as fails. math_19 fails every time for the strong model because of truncation. This is a cap artifact, not model inability, and it deserves one sentence in Caveats.
- **Cache hits.** Strong-greedy has 42 of 60 rows served from cache; strong-sampled has 76 of 180 (from the restarts). The README says cached rows keep their original latency, so this is fine, but it supports the "restarts" story.
- **Parallel runs.** `run_exp1_full.sh` ran the cheap and strong streams in parallel. The Reproduce block lists the commands sequentially. That is fine for reproducing scores, but readers should know the original latencies came from parallel streams.

## Stats

- **Sample size.** n = 60 tasks (20 per category), K = 3 sampled repeats, and 1 greedy run per model. The draft says this clearly and more than once. Per-category CIs (n = 20) are very wide: the strong digest Wilson interval spans 34–74%. Category-level comparisons (for example "digest least stable for strong": 30% vs 25% flips, which is 6 vs 5 tasks) are within noise. Say "highest observed", not "least stable".
- **CIs.** Wilson CIs are correct. Pooled CIs are correctly flagged as descriptive because of within-task correlation. The cluster bootstrap is the right tool. Good.
- **Paired tests (missing; the biggest opportunity).** All comparisons are on the same 60 tasks, so paired tests apply:
  - Cheap repeat 1 vs repeat 2 (the 15% vs 30% hook): 4 tasks pass only in r1 and 13 pass only in r2. Exact McNemar **p = 0.049**. A naive paired test would call two runs of the same model "significant". This is the clearest evidence for the thesis. Caveat: it is the most extreme of the 3 possible repeat pairs, which is a selection/multiple-comparison effect, so say so.
  - Strong vs cheap greedy: 33 tasks pass only for strong vs 2 only for cheap, p < 0.001. This is the only model-difference claim the data robustly supports. It is worth one line so readers don't think "everything is noise".
- **Trust threshold is conceptually mixed.** The 2 × bootstrap half-width measures *task-sampling* uncertainty: "what if I had drawn different tasks". A prompt A/B on the *same* 60 tasks is paired, so task-level variance largely cancels. Within-task sampling variance (from the per-task pass fractions) gives an SD of a two-run difference of about 5.2 pp for cheap and about 4.0 pp for strong. The draft already says the rule "is not a significance test" (good), but line 131 ("I would not believe any single-run improvement under roughly 16… or 19 points") applies a task-sampling quantity to a same-task comparison. Recommend either reframing the rule as a guard for claims about *the model in general*, or adding the paired view (see P1-1). Also note the oddity this creates: the "steadier" model gets the higher threshold. The draft explains this candidly, but the explanation shows the rule is measuring two different things.
- **Spread with K = 3 is a noisy statistic.** The range of 3 draws badly underestimates the true range. The draft hints at this ("three repeats that happen to land close together are not proof"). Good, keep it.
- **Multiple comparisons.** 8 category×model slices × several metrics are reported descriptively with no correction. That is acceptable if the language stays descriptive. The hook selects the max-min pair, and the post should acknowledge that this choice inflates the gap.
- **Overclaiming / causal language.**
  - L8 "It came from the model itself" → it came from *sampling randomness* (decoding at T=0.7). Suggest "It came from sampling randomness alone."
  - L101 "…because one missed constraint turns a pass into a fail" is a plausible mechanism, not a tested one. Soften to "plausibly because".
  - L89 "Its greedy run, at 73.3%, sits inside that band" compares a T=0 point with a T=0.7 band, which the Caveats (L149) say are different operating points. Add "(a different operating point, so this is only a sanity check)".
  - L89 "steadier in aggregate" is fine as a description. Don't generalize to "larger models are more stable" (the draft doesn't).

## Clarity & structure

- **Hook.** Excellent. A concrete number pair, a one-line stake, then the thesis. Keep it.
- **Flow.** Logical: motivation → design → scorecard → noise → flips → metric choice → rule → war story → caveats → checklist. The war story ("What went wrong on the shared box") interrupts the stats arc. Consider moving it after Caveats or folding it into a shorter "Engineering notes" box.
- **Missing Method/Setup block.** Models, quantization, hardware, temperatures, seeds, token caps (400/600/500), and the number of observations are spread across L65, L137 and L149. Add a 5-line "Setup at a glance" right after "The harness design" (text in P1-2). Limitations exist ("Caveats") and are good; add truncation and parallel streams.
- **Jargon.** "cheap"/"strong" are used as labels in charts but named only once (L65). Define them on first use and keep them consistent. "Wilson CI", "task-clustered bootstrap" and "flip rate" are each explained adequately. "address-space limit" and "non-finite values" are fine for this audience.
- **Length.** About 2,300 words in the body: fine for TA. Cuts: L16 (series roadmap) can shrink to one sentence. The second half of L129 (the strong-threshold explanation) can be tightened by about 40%. The Reproduce block could move to the repo README with a link, since 20 lines of CLI is heavy for Medium.
- **Checklist.** Strong closer. Consider adding "Did I run a paired test on the same tasks/seeds?"

## Title & subtitle

- **Current title:** "The Same Model Scored 15% and 30% on the Same Eval". Accurate, concrete and backed by the data. Slight cherry-pick (extremes of 3 runs), but the body says so. Keep or use an alternative.
- **Current subtitle** (≈146 chars): accurate and fine. It could name "local LLMs" more concretely and promise the takeaway (a rule).

Title alternatives:
1. "Same Model, Same Prompts, Double the Score: Measuring Eval Noise"
2. "Your LLM Eval Score Has a Noise Band. Here's How Wide Mine Was"
3. "One Eval Run Is Not a Result: Lessons from 480 Graded Answers"

Subtitle alternatives (≤200 chars):
1. "I ran two small local LLMs on 60 hand-written tasks, three seeds each. Pass rates swung by 15 points with nothing changed. Here is the harness and the rule I now use." (≈170)
2. "Deterministic graders, hidden tests, resumable runs and task-level bootstraps: what it took to tell real score changes from seed noise on a CPU-only eval." (≈155)
3. "A small, auditable eval harness for local LLMs, and why I now ignore single-run gains under ~15 points on a 60-task suite." (≈125)

## Images/tables

- All 6 referenced charts exist in `charts/exp1-full/` (headline-t0, repeats, noise-floor, flips, pass-vs-score, costs-t0). Tables are rendered as PNGs (`headline-t0.png`, `noise-floor.png`), which works on Medium/Substack. Good.
- n is labelled on every chart I opened (e.g. "n=60 × 3 repeats", "n=20 k=3"). Good.
- Issues:
  - Image paths are relative (`../charts/...`). They must be uploaded and replaced for Medium/Substack. `substack_paste*.html` exists; check that it still matches DRAFT.md after this edit (not verified).
  - Alt text is short. Captions should state n and T, e.g. "Strict pass rate per sampled repeat (dots) and greedy run (diamond); 60 tasks × 3 repeats, T=0.7."
  - `headline-t0.png` is titled "Exp1 headline results" (internal jargon) and shows "Sec/task" (4.27 / 29.19), which the draft says not to read as a benchmark. Retitle it or add a caption noting contention.
  - Charts say "cheap/strong" without model names. Add "(Qwen3-0.6B)" / "(Qwen3-4B)" in captions.
  - `repeats.png` shows the cheap-math 35 pp swing, but the text never mentions it. Use it.

## Rule checks

- **API keys/secrets:** none in DRAFT.md (grepped for key/token/Bearer/sk-/AIza/provider names; the only hit was "task-clustered"). The Gemini/OpenRouter/Codex details in `issues-found/04` are correctly *not* in the draft. PASS.
- **Employer name:** none found. PASS.
- **Fabricated numbers:** none. All 35 verifiable numeric claims match the data. The infra figures (8-core/16 GB, tok/s, 3×, thread split) come only from the author's notes in `issues-found/04`; I did not independently verify them against logs. PASS.
- **Localhost ports/URLs:** none in the draft. PASS.
- **Editor-notes section at end:** present (L200) and marked "remove before publishing". Fine.

## Prioritised fix list

**P0 (must fix)**
1. *(Applied)* Reproduce block: the analysis `--output-dir results/exp1-analysis-full` → `results/exp1-full` (the directory that actually holds the outputs).
2. Upload charts and replace the relative `../charts/...` paths before publishing; remove the Editor notes line.

**P1 (should fix)**
1. Add the paired-test paragraph after L87 (verified numbers):
   > "How surprising is a 15-point swing? Comparing the 15% and 30% runs task by task, 13 tasks passed only in the better run and 4 only in the worse one. An exact McNemar test gives p ≈ 0.05: a naive significance test would have declared two runs of the *same* model different. (I picked the most extreme of three pairs, which inflates the gap; that is exactly the trap.) By contrast, strong vs cheap greedy splits 33 to 2 on discordant tasks, p < 0.001. That difference is real."
2. Add "Setup at a glance" after "The harness design":
   > "- Models: Qwen3-0.6B Q8_0 ("cheap"), Qwen3-4B-Instruct-2507 Q4_K_M ("strong"), llama.cpp on an 8-core/16 GB CPU box
   > - Tasks: 60 (20 math, 20 Python, 20 JSON digests), hand-written
   > - Decoding: T=0 once; T=0.7 × 3 seeds (20261109–11); token caps 400/600/500 (math/code/digest)
   > - Grading: deterministic verifiers; pass = every check; score = fraction of checks
   > - Total: 480 graded answers"
3. Reframe the trust rule (L127/L131). Replace L131's first sentence with:
   > "So on this suite, I would not claim that a change makes the model *generally* better unless it beats roughly 16 points (small model) or 19 points (larger model). For an A/B on these same 60 tasks, the paired view is tighter: seed noise alone gives a run-to-run SD of about 4–5 points, so a paired test over repeated seeds is the right tool there."
4. L8: "It came from the model itself." → "It came from sampling randomness alone."
5. Add to Caveats: "Eight answers (out of 480) hit the generation token cap and were scored as failures; for the strong model, math_19 failed every time for this reason, so a few 'failures' are cap artifacts rather than wrong answers."
6. Add the cheap-math example in "A score has a noise band" after L81: "Within categories it was worse: the cheap model's math pass rate was 35%, 20% and 55% across the three seeds, a 35-point swing on 20 tasks."

**P2 (nice to have)**
1. L89: append "(greedy is a different operating point, so this is only a sanity check)".
2. L101: "Digest was the least stable category for the strong model" → "Digest had the highest observed flip rate for the strong model (6 of 20 tasks; the differences between categories are within noise)", and "because" → "plausibly because".
3. Captions with n/T and model names on every chart; retitle "Exp1 headline results" to "Greedy (T=0) scorecard, 60 tasks".
4. Trim the series roadmap (L16) to one sentence; tighten the L129 explanation.
5. Note in Reproduce that the original run executed the cheap and strong streams in parallel (`run_exp1_full.sh`), which is part of why latencies are contended.
6. Add "Did I compare variants with a paired test on the same tasks and seeds?" to the checklist.
7. Move "What went wrong on the shared box" after Caveats, or shorten it into a sidebar.

## Obvious fixes applied

Backup: `blog/DRAFT.pre_opus.md` (exact copy before editing).

| Location | Before | After | Reason |
|---|---|---|---|
| DRAFT.md, Reproduce block (L195) | `  --output-dir results/exp1-analysis-full \` | `  --output-dir results/exp1-full \` | `results/exp1-analysis-full` does not exist. The analysis outputs (summary.csv, noise-floor.csv, methodology.json listing the four exp1 runs) are in `results/exp1-full`. |

No typos were found. No other edits were made; everything else above is a recommendation only.
