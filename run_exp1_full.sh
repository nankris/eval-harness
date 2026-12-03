#!/bin/bash
# Full Exp1 protocol. Two streams in parallel (one per llama-server); greedy first (feeds Exp2/Exp3).
cd "$(dirname "$0")"
( python3 run.py --model cheap --repeats 1 --temperature 0 --cache results/cache-cheap.jsonl --output-dir results/exp1-cheap-greedy && \
  python3 run.py --model cheap --repeats 3 --temperature 0.7 --cache results/cache-cheap.jsonl --output-dir results/exp1-cheap-sampled ) > results/log-cheap.txt 2>&1 &
( python3 run.py --model strong --repeats 1 --temperature 0 --cache results/cache-strong.jsonl --output-dir results/exp1-strong-greedy && \
  python3 run.py --model strong --repeats 3 --temperature 0.7 --cache results/cache-strong.jsonl --output-dir results/exp1-strong-sampled ) > results/log-strong.txt 2>&1 &
wait
