#!/bin/bash
# Run both models sequentially. Start the inference servers before running this script.
set -euo pipefail
cd "$(dirname "$0")"
: "${CHEAP_MODEL_NAME:?Set CHEAP_MODEL_NAME to the server model identifier}"
: "${STRONG_MODEL_NAME:?Set STRONG_MODEL_NAME to the server model identifier}"
cheap_url="${CHEAP_BASE_URL:-http://127.0.0.1:8081/v1}"
strong_url="${STRONG_BASE_URL:-http://127.0.0.1:8082/v1}"
for model in cheap strong; do
  if [[ "$model" == cheap ]]; then model_name="$CHEAP_MODEL_NAME"; base_url="$cheap_url"; else model_name="$STRONG_MODEL_NAME"; base_url="$strong_url"; fi
  for mode in greedy sampled; do
    if [[ "$mode" == greedy ]]; then repeats=1; temperature=0; else repeats=3; temperature=0.7; fi
    python3 run.py --model "$model" --model-name "$model_name" --base-url "$base_url" --repeats "$repeats" --temperature "$temperature" --cache "local-$model-cache.jsonl" --output-dir "local-$model-$mode"
  done
done
