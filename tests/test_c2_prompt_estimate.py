"""C2 R2: offline three-profile estimate never lowers the 3.0M gate."""
import importlib.util
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    "c2_prompt_diet_estimate", os.path.join(ROOT, "tools", "c2_prompt_diet_estimate.py"))
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)


def test_three_profiles_pass_gate_without_lowering_it():
    d = mod.estimate()
    assert d["gate_per_task"] == 3_000_000
    assert d["gate_lowered"] is False and d["live_run"] is False
    assert len(d["profiles"]) == 3
    assert d["pass"] is True
    assert d["peak_after_est"] <= 3_000_000
    assert d["mean_after_est"] <= 3_000_000
    assert {r["task"] for r in d["profiles"]} == {
        "solar-witness-test-package", "data-hall-mep-routing-offset",
        "wind-diaphragm-shear"}
    for r in d["profiles"]:
        assert r["after_total_est"] <= r["before_total_input"]
        assert r["evidence_preserved"]["final_verification_not_truncated"] is True
