
## v3 GPU scale-up (2026-11-10)
- 18:00 IST Claude Opus 5.5 (claude-opus-5-5) review of the draft: blog/REVIEW_opus.md; obvious factual/typo fixes applied to blog/DRAFT.md (backup blog/DRAFT.pre_opus.md); substack_paste.html regenerated (old copy substack_paste.pre_opus.html). The Substack draft is NOT yet updated with these fixes.
- 18:40 IST v3 plan: ../GPU_PLAN.md. Models: cheap = Qwen3-4B-Instruct-2507 Q4_K_M (byte-identical to the v1/v2 strong model), strong = Qwen3-30B-A3B-Instruct-2507 Q4_K_M, llama.cpp b12230 CUDA on Kaggle T4 x2. Group: core3, notebook ../eval-harness/gpu/core3_v3_kaggle.ipynb, driver ../_gpu/gpu_driver.py. CPU smoke tests (0.6B) passed for this group's phases.
- 18:40 IST Kaggle push queued (both GPU batch slots held by another project's kernels); _gpu/kaggle_queue.sh retries every 5 min. Results will be imported into v3/ with _gpu/import_v3.py. v1/v2 results untouched.
