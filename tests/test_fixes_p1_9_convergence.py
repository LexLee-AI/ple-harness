import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve


def _agent(rubric, tokens=3_000_000, audit=0):
    a = serve.Agent.__new__(serve.Agent)
    a.rubric_layer = rubric
    a.cum_prompt_tokens = tokens
    a.audit_calls = audit
    a.audit_pass = False
    a.audit_attempts = 0
    a.verify_fails = 0
    a.convergence = False
    a._hc_hard_cap_reason = lambda: ""
    a.hc_elapsed_minutes = lambda: None
    return a


def test_checks_task_not_deferred_for_audit():
    a = _agent(False)
    assert a.hc_budget_deferred_reason() == "", "checks tasks have no audit layer; soft budget must not wait"
    assert a.hc_budget_reason() != "", "soft budget trigger must fire"
    # rubric tasks still defer until an audit attempt exists
    r = _agent(True)
    assert r.hc_budget_deferred_reason() != ""
    assert r.hc_budget_reason() == ""
    r.audit_attempts = 1
    assert r.hc_budget_reason() != ""


def test_pre_convergence_hc_gate_present():
    import inspect
    src = inspect.getsource(serve.Agent.run)
    i = src.find("Pre-convergence hard check")
    assert i >= 0
    assert "if await self.hc_gate() == \"bounce\"" in src[i:i + 900]


def test_unmapped_register_rows_fail_open_no_r_empty():
    out = {"rows": 0, "table_rows": 34, "verified": 0, "wrong": 0, "precision_est": 1.0}
    d = serve._hc_register_defects(out)
    assert not any(x.startswith("R_EMPTY:") for x in d), d
    d2 = serve._hc_register_defects({"rows": 0, "table_rows": 0})
    assert any(x.startswith("R_EMPTY:") for x in d2), d2


if __name__ == "__main__":
    test_checks_task_not_deferred_for_audit(); test_pre_convergence_hc_gate_present(); test_unmapped_register_rows_fail_open_no_r_empty(); print("ok")
