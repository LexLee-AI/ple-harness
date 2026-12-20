# Writeup v6 patch blocks — v4 layer, controlled ablation (grid v2), headroom

**Owner:** W line · **Base:** `master@4213fa9` (`writeup/WRITEUP.md`) · **Date:** 2026-12-20 (Wave 2)

**Scope.** Three whole-paragraph replacements in `writeup/WRITEUP.md` only. No other section is edited here.
All word counts are whitespace-split, the same counting unit as `tools/writeup_gate.py` (`word_counts`).
Starting budget on `master@4213fa9`: **body (including H1) = 1995**, **desc = 1976**, **desc+SHA = 1977** (limit 2000).

| Block | WRITEUP location | Old words | New words | Δ | Budget rule |
|---|---|---:|---:|---:|---|
| 1 — v4 layer | §2 Harness architecture, line 25 (anchor: `**v4 rubric layer.**`) | 55 | 55 | 0 | exact 1:1 |
| 2 — controlled ablation | §6 Results and ablation, line 60 (anchor: `**Ablation (runs 1–13`) | 119 | 88 incl. 3-word `<!-- GRID2 -->` placeholder | −31 | final block must be ≤119 words, so the GRID2 result sentence may be up to **34 words** replacing the 3-word placeholder |
| 3 — cost + headroom | §9 Cost and efficiency, line 94 (anchor: `The sweep spends`) | 71 | 71 | 0 | exact 1:1 |
| **After all three applied (placeholder still present)** | | | | **−31** | **body = 1964**, desc = 1945, desc+SHA = 1946 → PASS |
| **After GRID2 filled with a 34-word sentence** | | | | **0** | **body = 1995**, desc = 1976, desc+SHA = 1977 → PASS (0 headroom left; keep ≤34 words) |

---

## Block 1 — §2 Harness architecture: v4 layer (replace line 25)

### Delete (old paragraph, 55 words — whole paragraph)

**v4 rubric layer.** A requirements ledger numbers the instruction's asks (≤24 items); the worker answers each in a numbered `## Direct answers` block atop a text memo; a blind auditor, fresh context, sees only instruction and deliverable, quotes the sentence satisfying each item, and bounces missing or unverified items for ≤2 rounds before the verifier.

### Insert (new paragraph, 55 words — whole paragraph)

**v4 layer.** A requirements ledger extracts ≤16 quoted asks; the worker answers A1..An in a numbered `## Direct answers` block; a fresh-context blind auditor quotes each satisfying sentence and bounces gaps for ≤2 rounds. Hard checks M3–M7 (conflict, register, truth, contract, budget) bounce ≤8 defects; convergence caps at 12 M prompt tokens / $45 nominal.

### What changed and why (evidence)

- `≤24 items` → **`≤16 quoted asks`**: `serve.py@e50f288` line 185 `LEDGER_MAX_ITEMS = int(os.environ.get("LEDGER_MAX_ITEMS", "16"))`; ledger items carry a verbatim source quote (same file L2162–L2199).
- Added the deterministic **hard-check layer** missing from v5: `serve.py@e50f288` L2704–L2707 (`HARDCHECK_ENABLED`, `HC_ROUNDS`), L2729 `HC_MAX_DEFECTS = 8`; M3 conflict / M4 register / M5 truth / M6 contract / M7 budget are the five families in `serve.py@e50f288` L2700–L2701, L4546–L4547 and `writeup/figures/architecture_v5.svg` (copy fixed in PR #63, master `b4d739f`).
- Convergence caps: `HC_HARD_PROMPT_TOKENS` default `12000000` (L2739–L2740) and `HC_HARD_COST_USD` default `45` (L2742). `$45` is nominal list-price accounting only (cash outlay $0; see `writeup/ABLATION.md` cost wording). No "spent/paid" wording is used.
- Auditor still quotes the satisfying sentence and bounces gaps for ≤2 rounds (`AUDIT_ROUNDS` default `2`, L186); the old `before the verifier` clause is dropped to make room for hard checks within the same 55 words.

---

## Block 2 — §6 Results and ablation: controlled grid v2 (replace line 60)

### Delete (old paragraph, 119 words — whole paragraph)

**Ablation (runs 1–13, earlier builds; table in `RESULTS.md`).** v1 died with no submission. v2 (nudge + gate) produced a 40.7 kB `submission.zip` but register precision 0.20 → 0.000; v3 added the verifier and ledger. `footing` moved 0.0968 (5/17) → 0.2419 (9/17) once wrap-up made the verifier conclude and the worker prompt demanded cross-checking. `les` fell 0.305 → 0.146 despite two FAIL rounds with a real recomputation (D* 3.76 vs 3.74231 m). `engineers-estimate` cost most, 0.0652 (3/46): 160 steps, 84 min, 3.78 M tokens. `fire-test` shows the output-contract fix: 0.2163 (13/48) → 0.2356 (26/48) when 9 files were collected from `/app/files/output`. Run 13 stopped at 21 steps by a temporary token guard. Single trials, ±0.05–0.15 judge noise: directional, not causal.

### Insert (new paragraph, 88 words including the 3-word `<!-- GRID2 -->` placeholder)

**Controlled ablation (grid v2).** Two arms share one harness tree (`e50f288`), worker, judge and four rubric tasks (fill, shoring, footing, solar; n=4×1): only `submission.yaml` env differs, all seven harness switches on versus off. Pre-registered: mean Δ≥+0.10 or ≥3/4 improved with 0 INVALID. <!-- GRID2 --> Earlier single-task cross-version runs (runs 1–13; `RESULTS.md`) are non-controlled; cross-tree G1 and pilot pairs are confounded by tree and bundle several layers, with rubric judge noise ±0.05–0.15. We therefore claim no causal layer effect before grid v2; failed attempts are in `ABLATION.md` §3.

### Placeholder rule (do not lose the word budget)

- `<!-- GRID2 -->` is exactly 3 whitespace-split words (`<!--`, `GRID2`, `-->`).
- Reserve: block 2 is 88 words; old block was 119; **maximum 119**. Replacing the placeholder with a result sentence of **≤34 words** gives `88 − 3 + 34 = 119` → whole writeup returns to **1995 words** and still PASSes W1 (`desc+SHA 1977 ≤ 2000`). Do not exceed 34 words without trimming elsewhere in the same block and re-running the gate.
- Fill only after both arms finish and `runs/v4/grid2_readout.py` produces the pre-registered readout. Required facts in the fill: on-arm vs off-arm mean (and Δ), number of the 4 tasks improved, INVALID count, and run ids; do not report a result before the off-arm exists. On-arm is run `50625141366` (`agent/ablation-on-v1@1e2b404`); off-arm is `agent/ablation-off-v1@8202b3c` (to be dispatched by lead). Both arms: qwen worker+judge, four rubric tasks `fill-compaction-acceptance`, `shoring-design-verification`, `footing-settlement-verification`, `solar-supplemental-review`, n=4×1, shards=2.

### What changed and why (evidence)

- Replaces the non-controlled runs 1–13 narrative in the main writeup with the **pre-registered same-tree grid v2** design; the old run-by-run table stays in `RESULTS.md` and the non-controlled evidence stays in `writeup/ABLATION.md` §2 (G1: 0.160375 → 0.248219, Δ +0.087844, gate FAIL; pilot raw 0.126790 → 0.136503 with 4/10 INVALID; both 不可比).
- Same-tree design: `agent/ablation-on-v1@1e2b404` and `agent/ablation-off-v1@8202b3c` both parent `e50f288`; `git diff on..off -- ':!submission.yaml'` is empty; only 7 env keys differ in `submission.yaml` (`VERIFY_ROUNDS`, `LEDGER_ENABLED`, `AUDIT_ROUNDS`, `HARDCHECK_ENABLED`, `HC_ROUNDS`, `DELIVERABLE_GATE_ATTEMPTS`, `DELIVERABLE_NUDGE_AT`); cross-checked by F line (#4 `7886723932`) and QA (#4 `7886728510`).
- Pre-registered readout comes from lead-approved grid v2 proposal (#4 `7885339923`) / W report (#4 `7885358944`): `Δmean ≥ +0.10` **or** `≥3/4 improved` **with 0 INVALID** = signal; otherwise no signal; INVALID counts as 0 per Q-008 convention in the readout script.
- Noise scale `±0.05–0.15` is from `RESULTS.md` Key observation 4 (single-trial rubric judge noise), also recorded in `writeup/ABLATION.md` §0.

---

## Block 3 — §9 Cost and efficiency: cost + headroom (replace line 94)

### Delete (old paragraph, 71 words — whole paragraph)

The sweep spends 195.3 M tokens over 3,100 steps: 191,487,486 prompt (91.9% cached), 3,823,990 completion. Per task: mean 6.60 M prompt, 107 steps; completion is 1.96% of tokens. Accuracy plateaus at 2–4 M prompt tokens (mean 0.364, n=5) and falls beyond 8 M (0.027, n=8); no task above 2.5 M scores over 0.269; ρ(reward, prompt) = −0.62, ρ(reward, steps) = −0.57. Yield (reward per M tokens): 0.0201 overall; best `pre-application` 0.498.

### Insert (new paragraph, 71 words — whole paragraph)

The sweep spends 195.3 M tokens over 3,100 steps: 191,487,486 prompt (91.9% cached), 3,823,990 completion. Per-task mean 6.60 M prompt, 107 steps; completion 1.96%. Accuracy plateaus at 2–4 M prompt tokens (0.364, n=5), falls beyond 8 M (0.027, n=8); none >2.5M exceeds 0.269; ρ(reward,prompt)=−0.62, ρ(reward,steps)=−0.57. **Headroom:** full rubric recovery, checks fixed, bounds the mean at 0.5059 (+0.370 from 0.1354); 78.9% of lost rubric weight is missing statements; 0.494 remains in checks.

### What changed and why (evidence)

- Keeps the sweep totals, per-task mean, completion share, token-budget plateau, >8 M falloff, >2.5 M ceiling and both Spearman correlations. Drops the old 10-word `Yield (reward per M tokens)...` sentence to make room for the headroom clause at the same 71-word total; yield remains computable from `writeup/sweep29.json` (0.0201 overall; best `pre-application` 0.498) if the lead prefers to swap another clause back in.
- Headroom arithmetic (recomputed on master from `writeup/sweep29.json` and `writeup/sweep_failure_buckets.json`; QA independently reproduced the same numbers in PR #64 comment `7887236538`):
  - current 29-task mean **0.1354**; rubric 14 tasks mean **0.2326** → contribution `14×0.2326/29 = 0.1123`; if all rubric failures recovered with the 15 check tasks fixed: rubric contribution `14/29 = 0.4828`, total `0.1354 − 0.1123 + 0.4828 = 0.5059` (**+0.370**).
  - missing statement bucket: **684 / 867 = 78.9% of lost rubric weight** (total rubric weight 1159, passed 292 → lost 867; 684 / 1159 = 59.0% of all rubric weight). Source: `writeup/sweep_failure_buckets.json` `class_weight.c=684`, `class_share.c=0.7889`.
  - remaining **0.494** is what the 15 check tasks (12 hard checks + 3 checks-judge) must add to reach the absolute ceiling 1.0.
  - plateau `2–4 M prompt tokens mean 0.364, n=5`; >8 M `0.027, n=8`; ρ(reward,prompt) **−0.62**, ρ(reward,steps) **−0.57**; max above 2.5 M **0.269**; totals `195.3 M`, `191,487,486 prompt`, `91.9% cached`, `3,823,990 completion`, `3,100 steps`, `6.60 M prompt`, `107 steps`, `1.96%` — all from `writeup/sweep29.json` / `RESULTS_S2.md`, unchanged from the old paragraph.
- Style note: `ρ(reward,prompt)` has no spaces around the comma, `>2.5M` has no space, and `recovery, checks fixed,` is a comma parenthetical; all are deliberate to keep the paragraph at exactly 71 whitespace-split words.

---

## Verification performed for this patch file (simulation on `master@4213fa9` + this file)

Simulation applied the three whole-paragraph replacements in a scratch copy on `master@4213fa9`, ran `python3 writeup/sync_pack.py`, then `python3 tools/writeup_gate.py` and `python3 tools/claims_lint.py .`:

- With `<!-- GRID2 -->` still present: **body 1964, desc 1945, desc+SHA 1946 → `VERDICT: PASS`** (W1/W2/W3/W4 OK; `body = 1964 words` in `KAGGLE_PACK.md`).
- Replacing the 3-word placeholder with a 34-word dummy sentence: **body 1995, desc 1976, desc+SHA 1977 → `VERDICT: PASS`** (W1/W2/W3/W4 OK). This proves the reserved 34-word sentence fits the 2000-word limit exactly.
- `python3 tools/claims_lint.py .` exits 0 with this file present (scanned under `writeup/` once tracked; H3 no unexcused Route-A claim).

`writeup/v6_patches.md` itself is added under `writeup/` and is part of that lint; no stale Route-A sentence is quoted here.