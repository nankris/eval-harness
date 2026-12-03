# The Same Model Scored 15% and 30% on the Same Eval
### I built a small, auditable eval harness for local LLMs. Scoring answers was the easy part. Deciding when a score change was real was the hard part.

I ran the same model on the same 60 tasks with the same prompts three times. Only the sampling seed changed.

On one run it passed 9 tasks, or 15%. On another it passed 18, or 30%.

That gap is large enough to make an ordinary prompt tweak look like a breakthrough. It came from the model itself.

This is why I no longer trust a single evaluation run. A score is not just a property of a model and a prompt. It is also a sample from a process, shaped by decoding, task selection, grading, and the machine running the experiment.

I built a small harness to make those parts visible. It runs locally, saves every response, grades with deterministic checks, resumes after interruption, and measures variation across repeats.

The design was inspired by [“How to Build an Agent Eval You Can Trust”](https://medium.com/data-science-collective/how-to-build-an-agent-eval-you-can-trust-b306940b02f2). I took four ideas from it: grade with tests the agent never saw, rerun tasks, treat small changes as noise until shown otherwise, and check any LLM judge against a trusted reference.

This post is the foundation of a three-part series. The next post, on routing, reuses the harness to ask when a small model should hand work to a larger one. The one after that, on judges and verifiers, tests whether model-based graders agree with the deterministic reference.

## Why I built my own harness

My motivating use case was mundane: a daily digest. I wanted a model to turn a short set of items into strict JSON, keep the right facts, omit excluded items, respect word limits, and put mentions in a specified order.

“Looks good” was not enough. One extra key could break a downstream program. One forbidden item could make the digest misleading.

I also wanted to test code generation. Public examples are useful feedback for a model, but they are a weak grade. A function can hardcode those examples and fail everywhere else. So the grader needed cases that were never placed in the prompt.

Off-the-shelf benchmarks were not a good fit for these contracts. I wrote 60 original tasks: 20 math, 20 Python, and 20 constrained digests. This is not a claim that 60 tasks represent AI in general. It is a compact test bed I can inspect line by line.

Here is the flavor of the suite.

- A math task asks for the total cost of seven 18-credit sensor packs plus an 11-credit delivery fee. The expected answer is 137.

- A code task asks for `sum_between(values, low, high)`. The prompt includes two examples. The verifier also has six hidden cases, including an empty list, repeated boundary values, and `low > high`.

- A digest task supplies fictional patch notes and asks for strict JSON. It requires three short bullets mentioning Fjord, 4, Glint, and Haven, in order, while excluding Indigo and Jade.

The important split is between what the model sees and what the grader knows.

## The harness design

Math is the simplest category. The verifier extracts the last number from an `Answer:` line, or the last number in the response, then compares it with absolute tolerance `1e-6` and relative tolerance `1e-9`.

Code is more demanding. The harness extracts Python, starts a separate worker, and runs both public and hidden cases in fresh namespaces. Each task has a five-second whole-task timeout and a 256 MiB address-space limit. Tasks that promise not to mutate their inputs are checked for that too.

The central code is deliberately boring:

```python
def verify_math(task, answer):
    value = extract_number(answer)
    good = value is not None and math.isclose(
        value, task["answer"],
        rel_tol=task.get("rel_tol", 1e-9),
        abs_tol=task.get("abs_tol", 1e-6),
    )
    return _result({"numeric_answer": good})
```

Digest grading parses strict JSON and rejects fences, extra prose, duplicate keys, and non-finite values. It then checks exact keys, title length, bullet count, word limits, required and forbidden whole terms, and ordering. The score is the fraction of checks satisfied; a pass requires every check.

I tested the graders before trusting model results. All 60 reference answers passed every check. All 60 obviously wrong answers were rejected. For every code task, an implementation that handled only the two public examples passed those examples and failed the hidden grade. The repository has 18 unit-test methods covering the verifiers, timeouts, cache behavior, confidence intervals, and repeat metrics.

That still does not prove the graders are complete. Hidden cases are finite. The math verifier checks the conclusion, not the reasoning. Digest checks are lexical and structural, not a test of factual entailment or writing quality. A verifier only enforces the contract I encoded.

Every successful model call is appended to a JSONL cache and flushed before grading. The cache key includes the model, messages, and generation parameters. If a run dies halfway through, rerunning it fills the gaps instead of paying for every completed call again.

Both models ran through `llama.cpp` on CPU: Qwen3-0.6B Q8_0 as the cheap model and Qwen3-4B-Instruct-2507 Q4_K_M as the strong model. I ran greedy decoding at temperature 0 once, then three sampled repeats at temperature 0.7 with consecutive seeds. That is 480 graded answers in total: 60 tasks × (1 greedy + 3 sampled) × 2 models.

The strong model's sampled repeats were the slow part: 180 answers at a few tokens per second on a shared CPU, with several restarts along the way (more on that below).

## The greedy scorecard

On the 60 greedy tasks, the cheap model passed 13, or 21.7% (95% Wilson CI 13.1%–33.6%). The strong model passed 44, or 73.3% (95% Wilson CI 61.0%–82.9%). Each category has 20 tasks.

The cheap model passed 25% of math, 15% of code, and 25% of digest tasks. The strong model passed 90% of math, 75% of code, and 55% of digests.

![Greedy scorecard with Wilson intervals](../charts/exp1-full/headline-t0.png)

Those intervals are wide because the suite is small. They describe uncertainty over these observed task outcomes, not performance on some universal population of prompts.

## A score has a noise band

For the cheap model at temperature 0.7, the three strict pass rates were 23.3%, 15.0%, and 30.0%. The observed spread was 15 percentage points.

![Pass rates across repeated sampled runs](../charts/exp1-full/repeats.png)

The pooled result was 41 passes in 180 observations, or 22.8%. Its pooled 95% Wilson interval was 17.3%–29.4%, but the observations are not independent: each task appears three times. I therefore treat that interval as descriptive and keep the per-repeat intervals in the analysis output.

I also computed a task-clustered bootstrap that resamples the 60 tasks while retaining their repeats. Its 95% interval for the cheap sampled pass rate was 15.0%–30.6%, a half-width of 7.8 percentage points.

The strong model was steadier in aggregate. Its three sampled runs passed 47, 47, and 42 of 60 tasks (78.3%, 78.3%, 70.0%), a spread of 8.3 points. Pooled, that is 136 of 180, or 75.6%, with a task-clustered bootstrap interval of 66.1%–85.0% (half-width 9.4 points). Its greedy run, at 73.3%, sits inside that band.

The aggregate hides category-level noise, though. The strong model's code pass rate moved by 15 points across repeats (between 75% and 90%), the same size as the cheap model's whole-suite swing. A smaller overall spread did not mean every slice was stable.

![Observed noise bands](../charts/exp1-full/noise-floor.png)

## Flip rate: instability at the task level

Aggregate scores hide a second kind of movement. A task can switch between pass and fail even when the total barely changes.

For the cheap model, 22 of 60 tasks changed verdict at least once across the three sampled runs: a 36.7% flip rate. By category, the flip rates were 55% for math, 20% for code, and 35% for digest.

The strong model flipped less: 13 of 60 tasks (21.7%). By category, its flip rates were 10% for math, 25% for code, and 30% for digest. Digest was the least stable category for the strong model even though its mean digest score stayed above 96%, because one missed constraint turns a pass into a fail.

![Tasks whose verdict changed across repeats](../charts/exp1-full/flips.png)

This metric matters operationally. If a task flips, one successful demo is weak evidence that the system can reliably do it.

## Strict pass and partial credit tell different stories

The strong greedy model passed only 55% of digest tasks: 11 of 20, with a 95% Wilson interval of 34.2%–74.2%. Its mean digest score was 96.4%, with a task-bootstrap 95% interval of 94.3%–98.2%.

![Strict pass rate versus mean partial-credit score](../charts/exp1-full/pass-vs-score.png)

Both numbers are correct. They answer different questions.

The 96.4% mean says most individual constraints were satisfied. The 55% pass rate says almost half the outputs broke at least one part of the full contract. If the digest feeds a strict parser or publication workflow, the second number may be the relevant one.

Metric choice can therefore reverse the tone of the result. “Almost perfect on average” and “failed the contract 45% of the time” describe the same outputs.

## The smallest change I would trust

I wanted a practical rule for prompt and system changes. My heuristic is:

`trust threshold = max(observed repeat spread, 2 × bootstrap half-width)`

For the cheap sampled model, that is `max(15.0, 15.6) = 15.6` percentage points.

This is deliberately conservative. It is not a significance test and not a confidence interval for a paired difference. It is a guardrail: if a proposed change improves the pass rate by five points in one run, I do not call it a win when unchanged repeats already move by 15 points.

For the strong model it is `max(8.3, 2 × 9.4) = 18.9` points. That surprised me at first: the strong model's repeats moved less, yet its threshold is higher. The two numbers measure different things. The spread is how far three whole runs happened to land from each other. The bootstrap half-width asks how much the pooled score would move if I had drawn a different set of 60 tasks, and it was wider for the strong model. Three repeats that happen to land close together are not proof of a narrow band.

So on this suite, with three repeats, I would not believe any single-run improvement under roughly 16 points for the small model or 19 points for the larger one. That is a sobering number. It mostly says that 60 tasks and three repeats are enough to catch large regressions, not to rank small prompt tweaks. Tightening it means more tasks, more repeats, or a paired comparison on the same seeds.

## What went wrong on the shared box

The harness earned its keep before the analysis did.

Another process started a third model server on the same 8-core, 16 GB machine. The kernel repeatedly killed my strong server for running out of memory. A watchdog restarted the server and job, while the JSONL cache made each restart resume from completed calls.

CPU contention also pushed strong-model decoding from about 7 tokens per second down to roughly 2–3. My first configuration assigned six threads to each of two servers on eight cores; oversubscription made per-task latency about three times worse. I changed the split to two threads for the cheap server and five for the strong one.

As a result, the timing chart is evidence about these runs on this contended box, not a clean model-speed benchmark.

![Observed CPU latency and token cost](../charts/exp1-full/costs-t0.png)

## Caveats

This experiment has 60 hand-authored tasks and only three sampled repeats. The tasks reflect my interests, especially code contracts and constrained digests. The models are small, quantized, local models, so the results should not be projected onto larger hosted systems.

Temperature 0.7 sampling is a different operating point from greedy decoding, not merely greedy decoding with error bars. Seeds help organize repeats, but exact reproducibility also depends on the server build and hardware.

Finally, deterministic does not mean objective. The verifiers are reliable at checking what they encode. They are silent about everything else. If I use an LLM judge for qualities such as style or factual support, I need to validate it against a trusted set before accepting its grades.

## My checklist now

Before I trust an AI evaluation, I ask:

- Are the grading cases hidden from the model?
- Do reference answers pass and obvious wrong answers fail?
- Can a public-test-only solution cheat the code grade?
- Are strict success and partial credit reported separately?
- Did I rerun sampled tasks with several seeds?
- How many tasks flip verdict?
- Is the claimed improvement larger than the observed noise band?
- Can the run resume without losing or duplicating evidence?
- If an LLM judges outputs, has it been checked against a trusted reference?
- Are latency claims isolated from CPU and memory contention?

The main lesson is simple. Building a grader is not the same as building an evaluation. An evaluation also needs repeatability, failure recovery, uncertainty, and a rule for deciding when a change is large enough to matter.

## Reproduce it

From `eval-harness`:

```bash
python3 -m unittest discover -s tests -v
python3 validate_references.py

python3 run.py --model cheap --repeats 1 --temperature 0 \
  --cache results/cache-cheap.jsonl \
  --output-dir results/exp1-cheap-greedy
python3 run.py --model cheap --repeats 3 --temperature 0.7 \
  --cache results/cache-cheap.jsonl \
  --output-dir results/exp1-cheap-sampled

python3 run.py --model strong --repeats 1 --temperature 0 \
  --cache results/cache-strong.jsonl \
  --output-dir results/exp1-strong-greedy
python3 run.py --model strong --repeats 3 --temperature 0.7 \
  --cache results/cache-strong.jsonl \
  --output-dir results/exp1-strong-sampled

python3 analyze_exp1.py \
  results/exp1-cheap-greedy results/exp1-strong-greedy \
  results/exp1-cheap-sampled results/exp1-strong-sampled \
  --output-dir results/exp1-analysis-full \
  --charts-dir charts/exp1-full
```

---
*Editor notes (remove before publishing): alternative titles: Your Eval Score Has a Noise Band; One Eval Run Is Not a Result. Charts are in eval-harness/charts/exp1-full/. Series: part 1 of 3 (router and judge-vs-verifier posts follow).*
