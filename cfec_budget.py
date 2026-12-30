"""P2-03: three-stage prompt budget, no-progress stop, and cost/quality metrics.

Pure, deterministic, stdlib only.  No network, no model calls, no task names,
no fixed answers: the harness feeds cumulative token counts and validator
counts in, the tracker returns the stage, stop decisions and the metrics
payload.  Everything is OFF unless ``CFEC_BUDGET_ENABLED=1``.

Stages (prompt tokens):
  0 .. 2.0M      explore   normal work (skeleton / evidence / first build)
  2.0M .. 5.0M   complete  finish obligations and re-computation first
  5.0M .. 8.0M   repair    only fix validator failures (repair-only prompt)
  >= 10.0M       stop      hard stop (or nominal cost >= $30 at list price)
"""
from __future__ import annotations

import time
from typing import Any

SCHEMA = "cfec-budget-metrics/1"

STAGE_EXPLORE = "explore"
STAGE_COMPLETE = "complete"
STAGE_REPAIR = "repair"
STAGE_STOP = "stop"

PROMPT_USD_PER_MTOK = 3.0
COMPLETION_USD_PER_MTOK = 15.0


def nominal_cost(prompt_tokens: int, completion_tokens: int,
                 prompt_usd_per_mtok: float = PROMPT_USD_PER_MTOK,
                 completion_usd_per_mtok: float = COMPLETION_USD_PER_MTOK) -> float:
    """List-price nominal cost in USD (cash spend stays $0 on the flat plan)."""
    p = max(0, int(prompt_tokens or 0))
    c = max(0, int(completion_tokens or 0))
    return round(p / 1e6 * float(prompt_usd_per_mtok)
                 + c / 1e6 * float(completion_usd_per_mtok), 6)


def stage_for(prompt_tokens: int, *, complete_at: int = 2_000_000,
              repair_at: int = 5_000_000, hard_prompt: int = 10_000_000) -> str:
    """Map cumulative prompt tokens to a budget stage (thresholds inclusive)."""
    p = max(0, int(prompt_tokens or 0))
    if hard_prompt > 0 and p >= hard_prompt:
        return STAGE_STOP
    if repair_at > 0 and p >= repair_at:
        return STAGE_REPAIR
    if complete_at > 0 and p >= complete_at:
        return STAGE_COMPLETE
    return STAGE_EXPLORE


def stage_prompt(stage: str, *, prompt_tokens: int = 0,
                 defects: list[str] | None = None) -> str:
    """System/user hint injected once per stage transition (empty for explore)."""
    defects = [str(d)[:180] for d in (defects or [])][:8]
    if stage == STAGE_COMPLETE:
        return (
            "[harness CFEC budget] stage=complete prompt_tokens=%d. Prioritize "
            "finishing the declared obligations and re-computing the delivered "
            "values: complete every required sheet/section/entity, then verify "
            "with the real check command. Do not start new exploration.\n"
            % int(prompt_tokens or 0))
    if stage == STAGE_REPAIR:
        body = (
            "[harness CFEC budget] stage=repair-only prompt_tokens=%d. Only fix "
            "the validator failures below; do not add scope, do not rewrite "
            "passing parts, and re-run the validator after each edit.\n"
            % int(prompt_tokens or 0))
        if defects:
            body += "validator defects:\n" + "\n".join("- " + d for d in defects) + "\n"
        return body
    return ""


class BudgetTracker:
    """Cumulative-token stage machine + no-progress detector + metrics ledger."""

    def __init__(self, *, enabled: bool = False, complete_at: int = 2_000_000,
                 repair_at: int = 5_000_000, hard_prompt: int = 10_000_000,
                 hard_nominal: float = 30.0, t0: float | None = None,
                 prompt_usd_per_mtok: float = PROMPT_USD_PER_MTOK,
                 completion_usd_per_mtok: float = COMPLETION_USD_PER_MTOK) -> None:
        self.enabled = bool(enabled)
        self.complete_at = int(complete_at)
        self.repair_at = int(repair_at)
        self.hard_prompt = int(hard_prompt)
        self.hard_nominal = float(hard_nominal)
        self.prompt_usd_per_mtok = float(prompt_usd_per_mtok)
        self.completion_usd_per_mtok = float(completion_usd_per_mtok)
        self.t0 = float(t0 if t0 is not None else time.time())
        self.stage = STAGE_EXPLORE
        self.injected: set[str] = set()
        self.stop_reason = ""
        self.no_progress_stop = False
        self.run_cost_budget_hit = False
        self.skeleton_created_sec: float | None = None
        self.first_valid_artifact_sec: float | None = None
        self.defects_before: int | None = None
        self.defects_after: int | None = None
        self.obligations_total = 0
        self.obligations_covered = 0
        self.final_artifact_sha256 = ""
        self.last_defects: list[str] = []
        self._last_probe: tuple[int | None, str] | None = None
        self._stagnant = 0

    # -- clock -----------------------------------------------------------
    def elapsed(self) -> float:
        return max(0.0, round(time.time() - self.t0, 3))

    def mark_skeleton(self) -> None:
        if self.skeleton_created_sec is None:
            self.skeleton_created_sec = self.elapsed()

    def mark_valid_artifact(self) -> None:
        if self.first_valid_artifact_sec is None:
            self.first_valid_artifact_sec = self.elapsed()

    # -- stage machine ---------------------------------------------------
    def evaluate(self, prompt_tokens: int, completion_tokens: int = 0) -> dict[str, Any]:
        """Return {stage, changed, stop, reason, prompt} for this cumulative state."""
        cost = nominal_cost(prompt_tokens, completion_tokens,
                            self.prompt_usd_per_mtok, self.completion_usd_per_mtok)
        stage = stage_for(prompt_tokens, complete_at=self.complete_at,
                          repair_at=self.repair_at, hard_prompt=self.hard_prompt)
        reason = ""
        if self.hard_nominal > 0 and cost >= self.hard_nominal:
            stage, reason = STAGE_STOP, "nominal_cost>=%.2f" % self.hard_nominal
        if self.hard_prompt > 0 and int(prompt_tokens or 0) >= self.hard_prompt:
            stage, reason = STAGE_STOP, "prompt_tokens>=%d" % self.hard_prompt
        if stage == STAGE_STOP and not reason:
            reason = "prompt_tokens>=%d" % self.hard_prompt
        changed = stage != self.stage
        if stage == STAGE_STOP:
            self.run_cost_budget_hit = True
            if not self.stop_reason:
                self.stop_reason = reason
        self.stage = stage
        prompt = ""
        if changed and stage in (STAGE_COMPLETE, STAGE_REPAIR) and stage not in self.injected:
            prompt = stage_prompt(stage, prompt_tokens=int(prompt_tokens or 0),
                                  defects=self.last_defects)
            self.injected.add(stage)
        return {"stage": stage, "changed": changed, "stop": stage == STAGE_STOP,
                "reason": reason, "prompt": prompt, "nominal_cost": cost}

    def should_stop(self) -> tuple[bool, str]:
        if not self.enabled:
            return False, ""
        if self.no_progress_stop:
            return True, "no_progress_stop"
        if self.stage == STAGE_STOP:
            return True, self.stop_reason or "budget_stop"
        return False, ""

    # -- no-progress -----------------------------------------------------
    def observe(self, defects: int | list[str] | None, artifact_hash: str) -> dict[str, Any]:
        """Track validator defect count + artifact hash across gates.

        Two consecutive observations with a non-decreasing defect count and an
        unchanged artifact hash mean the repair loop is not converging.
        """
        if isinstance(defects, (list, tuple)):
            self.last_defects = [str(d)[:200] for d in defects][:12]
            n = len(defects)
        else:
            n = int(defects or 0)
        h = str(artifact_hash or "")
        if self.defects_before is None:
            self.defects_before = n
        self.defects_after = n
        if h:
            self.final_artifact_sha256 = h
        prev = self._last_probe
        triggered = False
        if prev is not None and h and prev[1] == h and n >= int(prev[0] or 0):
            self._stagnant += 1
        elif prev is not None and h and prev[1] == h and n < int(prev[0] or 0):
            self._stagnant = 0
        elif prev is not None and h and prev[1] != h:
            self._stagnant = 0
        else:
            # No comparable hash yet: count only identical (None, "") probes.
            if prev is not None and prev[1] == h and n >= int(prev[0] or 0):
                self._stagnant += 1
            else:
                self._stagnant = 0
        if self._stagnant >= 1:  # this observation + one previous = 2 rounds
            triggered = True
            self.no_progress_stop = True
        self._last_probe = (n, h)
        return {"no_progress_stop": triggered, "defects": n, "hash": h,
                "stagnant_rounds": self._stagnant + 1 if triggered else self._stagnant}

    # -- metrics ---------------------------------------------------------
    def metrics(self, *, prompt_tokens: int, completion_tokens: int,
                cfec_enabled: bool, evidence_enabled: bool = False,
                cfec_bounces: int = 0, participation: str = "") -> dict[str, Any]:
        return {
            "schema_version": SCHEMA,
            "cfec_enabled": bool(cfec_enabled),
            "cfec_budget_enabled": bool(self.enabled),
            "cfec_evidence_enabled": bool(evidence_enabled),
            "participation": participation,
            "skeleton_created_sec": self.skeleton_created_sec,
            "first_valid_artifact_sec": self.first_valid_artifact_sec,
            "validator_defects_before": self.defects_before,
            "validator_defects_after": self.defects_after,
            "obligations_covered": int(self.obligations_covered or 0),
            "obligations_total": int(self.obligations_total or 0),
            "prompt_tokens": int(prompt_tokens or 0),
            "completion_tokens": int(completion_tokens or 0),
            "nominal_cost": nominal_cost(prompt_tokens, completion_tokens,
                                         self.prompt_usd_per_mtok,
                                         self.completion_usd_per_mtok),
            "final_artifact_sha256": self.final_artifact_sha256 or "",
            "budget_stage": self.stage,
            "no_progress_stop": bool(self.no_progress_stop),
            "cfec_bounces": int(cfec_bounces or 0),
            "run_cost_budget_hit": bool(self.run_cost_budget_hit),
            "elapsed_sec": self.elapsed(),
            "thresholds": {
                "complete_at": self.complete_at,
                "repair_at": self.repair_at,
                "hard_prompt": self.hard_prompt,
                "hard_nominal": self.hard_nominal,
            },
            "pricing_usd_per_mtok": {
                "prompt": self.prompt_usd_per_mtok,
                "completion": self.completion_usd_per_mtok,
            },
        }

    def log_line(self, prompt_tokens: int, completion_tokens: int) -> str:
        return (
            "cfec budget: stage=%s prompt_tokens=%d completion_tokens=%d "
            "nominal_cost=%.4f no_progress_stop=%s run_cost_budget_hit=%s" % (
                self.stage, int(prompt_tokens or 0), int(completion_tokens or 0),
                nominal_cost(prompt_tokens, completion_tokens,
                             self.prompt_usd_per_mtok, self.completion_usd_per_mtok),
                self.no_progress_stop, self.run_cost_budget_hit))
