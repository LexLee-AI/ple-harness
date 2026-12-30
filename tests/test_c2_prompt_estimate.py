"""C2 R2: estimator must fail closed without per-request replay fixture."""
import importlib.util
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    "c2_prompt_diet_estimate", os.path.join(ROOT, "tools", "c2_prompt_diet_estimate.py"))
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)


def test_without_fixture_fails_closed_and_never_lowers_gate():
    d = mod.estimate(fixture_path=os.path.join("/nonexistent", "replay_fixture.json"))
    assert d["gate_per_task"] == 3_000_000
    assert d["gate_lowered"] is False and d["live_run"] is False
    assert d["pass"] is False and d["status"] == "insufficient_evidence"
    assert "hard-coded f/g" in d["reason"]


def test_fixture_requires_p1_fail_and_115_safety(tmp_path):
    fx = {"p1_profile_must_fail": True,
          "profiles": [{"task": t, "requests": [{"input_tokens_est": 1_000_000}],
                        "verifier_tokens": 0} for t in mod.TASKS]}
    p = tmp_path / "replay_fixture.json"
    p.write_text(json.dumps(fx), encoding="utf-8")
    d = mod.estimate(fixture_path=str(p))
    assert d["pass"] is False and "P1" in d["reason"]

    fx["p1_profile_must_fail"] = False
    fx["profiles"][0]["verifier_tokens"] = 100_000
    p.write_text(json.dumps(fx), encoding="utf-8")
    d = mod.estimate(fixture_path=str(p))
    # 1.0M * 1.15 + 0.1M = 1.25M <= 3M
    assert d["profiles"][0]["release_upper"] == 1_250_000
    assert d["pass"] is True and d["status"] == "pass"
