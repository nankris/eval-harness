# Infrastructure and access issues (Nov 9-10 2026)

- **No usable hosted API.** The box's Gemini key returns HTTP 402 (prepaid credits depleted) on every model, including Gemma; the OpenRouter key returns 401 "User not found" even for `:free` models. Everything therefore ran on local llama.cpp (CPU) with Qwen3-0.6B Q8_0 and Qwen3-4B-Instruct-2507 Q4_K_M. Cost: $0.
- **Shared box, OOM kills.** Another project started its own llama-server (Qwen3-1.7B, port 8083) on the same 8-core / 16 GB box. The kernel OOM-killed our strong server repeatedly (e.g. `Out of memory: Killed process ... llama-server`, ~6 GB anon RSS). Fix: `_tools/watchdog*.sh` restarts servers and reruns jobs; all calls are cached in JSONL so reruns only fill gaps.
- **CPU contention.** Strong-model decode dropped from ~7 tok/s to ~2-3 tok/s while three servers shared the CPU. All latency/seconds numbers are wall-clock on a contended box and are noisy; compare them only within a run.
- **Thread oversubscription.** First launch gave both servers 6 threads on 8 cores; per-task latency was ~3x worse. Fixed by splitting threads (cheap 2, strong 5).
- **Tooling.** Main Codex account hit its usage limit mid-run (resets 4:16 AM IST); work moved to the second Codex profile (`CODEX_HOME=~/.codex2`). The Claude CLI's login has expired ("OAuth session expired"), so Claude was not used.

## Exp1 full run completion (Nov 10 2026)
- Strong sampled run (180 calls) needed several watchdog restarts after OOM kills (02:24, 02:48 IST, plus earlier ones); it completed at 03:36 IST with 136/180 passes. Cache-based resume meant no completed call was repeated.
- The strong sampled run was paused for about 30 minutes (01:32–02:05 IST) so the judge-vs-verifier ablation could use the strong server; no results were affected.
- Latencies in `results/exp1-full` mix periods of heavy and light contention (e.g. one math task took 115 s). Treat sec/task as indicative only.
- Noise-floor caveat: with 3 repeats, the observed spread (strong 8.3 pp) can be smaller than the task-bootstrap half-width (strong 9.4 pp); the "smallest change I'd trust" rule takes the max of spread and 2x half-width for that reason.
