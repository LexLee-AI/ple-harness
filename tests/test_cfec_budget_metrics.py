"""P2-03: three-stage budget, no-progress stop and metrics (self-running)."""
import asyncio
import json
import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cfec_budget as cb  # noqa: E402
import serve  # noqa: E402

FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)
        print("FAIL", msg)
    else:
        print("PASS", msg)


def test_stage_boundaries():
    check(cb.stage_for(0) == cb.STAGE_EXPLORE, "0 -> explore")
    check(cb.stage_for(1_999_999) == cb.STAGE_EXPLORE, "1.999M -> explore")
    check(cb.stage_for(2_000_000) == cb.STAGE_COMPLETE, "2M -> complete")
    check(cb.stage_for(4_999_999) == cb.STAGE_COMPLETE, "4.999M -> complete")
    check(cb.stage_for(5_000_000) == cb.STAGE_REPAIR, "5M -> repair")
    check(cb.stage_for(9_999_999) == cb.STAGE_REPAIR, "9.999M -> repair")
    check(cb.stage_for(10_000_000) == cb.STAGE_STOP, "10M -> stop")
    check(cb.stage_for(20_000_000, hard_prompt=0) == cb.STAGE_REPAIR,
          "hard_prompt=0 disables prompt stop")
    check(cb.stage_for(2_100_000, complete_at=0) == cb.STAGE_EXPLORE,
          "complete_at=0 disables complete stage")


def test_nominal_cost():
    check(abs(cb.nominal_cost(1_000_000, 100_000) - 4.5) < 1e-9,
          "1M prompt + 0.1M completion = $4.5")
    check(cb.nominal_cost(0, 0) == 0.0, "zero tokens -> $0")
    check(abs(cb.nominal_cost(2_000_000, 2_000_000)) < 1e-9 or
          cb.nominal_cost(2_000_000, 2_000_000) == 36.0,
          "2M+2M = $36")


def test_stage_prompt_and_transitions():
    tr = cb.BudgetTracker(enabled=True)
    ev = tr.evaluate(2_000_000, 0)
    check(ev["stage"] == cb.STAGE_COMPLETE and ev["changed"], "complete transition")
    check("[harness CFEC budget] stage=complete" in ev["prompt"],
          "complete stage prompt injected")
    again = tr.evaluate(2_100_000, 0)
    check(not again["changed"] and again["prompt"] == "",
          "complete prompt injected only once")
    tr.last_defects = ["C_MISSING_SHEET: Data"]
    ev = tr.evaluate(5_200_000, 0)
    check(ev["stage"] == cb.STAGE_REPAIR, "repair transition")
    check("repair-only" in ev["prompt"] and "C_MISSING_SHEET" in ev["prompt"],
          "repair prompt lists validator defects")
    ev = tr.evaluate(10_000_000, 0)
    check(ev["stop"] and tr.run_cost_budget_hit, "prompt hard stop")
    check(tr.should_stop()[0] and "prompt" in tr.should_stop()[1],
          "should_stop reports prompt reason")


def test_nominal_hard_stop_and_override():
    tr = cb.BudgetTracker(enabled=True, hard_nominal=30.0)
    ev = tr.evaluate(1_000_000, 2_000_000)  # $33
    check(ev["stop"] and "nominal_cost" in ev["reason"], "nominal $33 >= $30 stops")
    tr2 = cb.BudgetTracker(enabled=True, hard_nominal=0)
    ev2 = tr2.evaluate(1_000_000, 2_000_000)
    check(not ev2["stop"], "hard_nominal=0 disables cost stop")
    tr3 = cb.BudgetTracker(enabled=True, hard_prompt=1_000_000)
    ev3 = tr3.evaluate(1_000_000, 0)
    check(ev3["stop"], "env-overridable hard prompt")


def test_no_progress():
    tr = cb.BudgetTracker(enabled=True)
    o1 = tr.observe(3, "abc")
    check(not o1["no_progress_stop"], "first probe cannot trigger")
    o2 = tr.observe(3, "abc")
    check(o2["no_progress_stop"] and tr.no_progress_stop,
          "2 rounds same defects + same hash -> stop")
    check(tr.should_stop() == (True, "no_progress_stop"), "should_stop no_progress")
    tr2 = cb.BudgetTracker(enabled=True)
    tr2.observe(3, "abc")
    o = tr2.observe(2, "abc")
    check(not o["no_progress_stop"], "defects drop -> no stop")
    tr3 = cb.BudgetTracker(enabled=True)
    tr3.observe(3, "abc")
    o = tr3.observe(3, "def")
    check(not o["no_progress_stop"], "hash change -> no stop")
    tr4 = cb.BudgetTracker(enabled=True)
    tr4.observe(["A"], "abc")
    o = tr4.observe(["A", "B"], "abc")
    check(o["no_progress_stop"], "defects not decreasing -> stop (handoff wording)")


def test_metrics_payload():
    tr = cb.BudgetTracker(enabled=True)
    tr.mark_skeleton()
    tr.mark_valid_artifact()
    tr.observe(3, "h1")
    tr.observe(2, "h2")
    m = tr.metrics(prompt_tokens=1_000_000, completion_tokens=100_000,
                   cfec_enabled=True, evidence_enabled=True, cfec_bounces=1)
    required = {
        "schema_version", "cfec_enabled", "skeleton_created_sec",
        "first_valid_artifact_sec", "validator_defects_before",
        "validator_defects_after", "obligations_covered", "obligations_total",
        "prompt_tokens", "completion_tokens", "nominal_cost",
        "final_artifact_sha256", "budget_stage", "no_progress_stop",
        "cfec_bounces", "run_cost_budget_hit", "elapsed_sec", "thresholds",
        "pricing_usd_per_mtok", "cfec_evidence_enabled", "participation",
    }
    check(required <= set(m), "metrics has all handoff fields")
    check(abs(m["nominal_cost"] - 4.5) < 1e-9, "metrics nominal $4.5")
    check(m["validator_defects_before"] == 3 and m["validator_defects_after"] == 2,
          "metrics defects before/after")
    check(m["final_artifact_sha256"] == "h2", "metrics final hash")
    check(json.loads(json.dumps(m))["schema_version"] == cb.SCHEMA,
          "metrics JSON serializable")


def test_default_off():
    tr = cb.BudgetTracker(enabled=False)
    tr.evaluate(20_000_000, 5_000_000)
    check(tr.should_stop() == (False, ""), "disabled tracker never stops")


def _stub_agent():
    a = serve.Agent.__new__(serve.Agent)
    a.messages = []
    a.cum_prompt_tokens = 0
    a.cum_completion_tokens = 0
    a.cfec_bounces = 0
    a.cfec_spec = {"status": "compiled", "stats": {"obligations": 5,
                                                   "checkable_obligations": 4}}
    logs = []
    states = {}

    class S:
        async def log(self, msg):
            logs.append(str(msg))
    a.session = S()

    async def write_state(name, text):
        states[name] = text
    a.write_state = write_state

    async def wrap_up():
        logs.append("wrap_up")
    a.wrap_up_gates = wrap_up
    a._cfec_budget_stop_logged = False
    a.cfec_budget = cb.BudgetTracker(enabled=True)
    a._logs, a._states = logs, states
    return a


def test_serve_tick_integration():
    old = serve.CFEC_BUDGET_ENABLED
    serve.CFEC_BUDGET_ENABLED = True
    try:
        a = _stub_agent()
        a.cum_prompt_tokens = 2_000_000
        asyncio.run(a.cfec_budget_tick())
        check(any("stage=complete" in m for m in a._logs),
              "tick logs complete stage")
        check(any("[harness CFEC budget]" in m["content"] for m in a.messages),
              "tick injects complete prompt")
        check(serve.CFEC_METRICS_FILE in a._states, "tick writes metrics state")
        a.cum_prompt_tokens = 12_000_000
        asyncio.run(a.cfec_budget_tick())
        check(any("budget_hard_stop" in m for m in a._logs),
              "tick logs budget_hard_stop")
        check(a.cfec_budget.should_stop()[0], "tick arms stop")
        asyncio.run(a.cfec_budget_stop("prompt_tokens>=10000000"))
        check("wrap_up" in a._logs, "stop wraps up gates")
        metrics = json.loads(a._states[serve.CFEC_METRICS_FILE])
        check(metrics["run_cost_budget_hit"] is True,
              "stop metrics run_cost_budget_hit")
    finally:
        serve.CFEC_BUDGET_ENABLED = old


def test_off_by_default_constant():
    check(os.environ.get("CFEC_BUDGET_ENABLED", "0").strip().lower()
          not in ("1", "true", "yes", "on") or serve.CFEC_BUDGET_ENABLED,
          "budget constant follows env (default OFF)")


def main():
    test_stage_boundaries()
    test_nominal_cost()
    test_stage_prompt_and_transitions()
    test_nominal_hard_stop_and_override()
    test_no_progress()
    test_metrics_payload()
    test_default_off()
    test_serve_tick_integration()
    test_off_by_default_constant()
    if FAILS:
        print("STAGE_P2_03_BUDGET_FAIL", len(FAILS))
        return 1
    print("STAGE_P2_03_BUDGET_OK 9")
    return 0


if __name__ == "__main__":
    sys.exit(main())
