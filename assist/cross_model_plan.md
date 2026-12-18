# Cross-model generalisability — plan (Stage 1 rubric #3, 15 pts)

Rubric text: *"Test on the 29 public dev tasks with at least two models (including any
local open-weight or personal API models), ideally across model families. Report which
changes help every model, which help only one, and how model choice shifts accuracy
and token cost. Put the comparison table in your Writeup and commit your single target
google-cloud/<id> model_api in submission.yaml for Stage 2."*

## What we already have

- Runs 4–11: one worker model, SiliconFlow `deepseek-ai/DeepSeek-V3.2` (same model also
  the rubric judge) → the current writeup is honest that it is one family.
- Run 1: `deepseek-v4-pro` on `wind-diaphragm-shear` → died on quota, 0.000 (no usable
  comparison).
- No other model has run the harness.

## Cheapest credible addition (only after artifacts/ are complete; serial dispatch only)

Same harness commit, same judge (`deepseek-ai/DeepSeek-V3.2` via SiliconFlow) so the
judge is held constant; vary only the worker model. Two extra open-weight models from
**different families** on SiliconFlow (same `MODEL_API_KEY`, no new secret):

| cell | model (SiliconFlow id — verify with `GET /v1/models` first) | tasks |
|---|---|---|
| A | a Qwen-family model (e.g. `Qwen/Qwen3-235B-A22B-Instruct-2507`) | footing, fire-test |
| B | a GLM or Kimi-family model (e.g. `zai-org/GLM-4.6`, `moonshotai/Kimi-K2-Instruct`) | footing, fire-test |

Why these two tasks: existing DeepSeek-V3.2 baselines on the same harness
(footing v3.2.2 = 0.2419, 58 steps, 1.10 M tokens, 1041 s; fire-test v3.3 = 0.2356,
46 steps, 0.996 M tokens, 1415 s) and they are the two cheapest rubric tasks with a
known deliverable contract.

Cost estimate: one rubric task cell ≈ 20–45 min wall + HF download (~3–7 min) + image
build reuse; 4 cells ≈ 2–4 h serial. **Dispatch one at a time** (SiliconFlow account
TPM limit 50602 starves concurrent runs; judge calls compete for the same quota).

## Table to put in the Writeup

| model | family | task | score | criteria | steps | total tokens | wall s | notes |
|---|---|---|---|---|---|---|---|---|
| DeepSeek-V3.2 | DeepSeek | footing | 0.2419 | 9/17 | 58 | 1.12 M | 1041 | v3.2.2 |
| DeepSeek-V3.2 | DeepSeek | fire-test | 0.2356 | 26/48 | 46 | 1.00 M | 1415 | v3.3 |
| <model A> | Qwen | footing | | | | | | v3.4 |
| <model A> | Qwen | fire-test | | | | | | v3.4 |
| <model B> | GLM/Kimi | footing | | | | | | v3.4 |
| <model B> | GLM/Kimi | fire-test | | | | | | v3.4 |

Then one paragraph: what is common across models (does the deliverable gate / verifier
help every model?), what is model-specific, and how tokens per task shift with model.

If no time is left after the 29-task artifacts sweep, say plainly in the Writeup:
one model family tested (DeepSeek-V3.2 worker = judge; one quota-dead deepseek-v4-pro
run), plus the `google-cloud/<id>` model committed for Stage 2 — and do not claim a
cross-model result that was not run.