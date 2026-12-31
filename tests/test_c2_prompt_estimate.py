"""C2 R2: estimator must fail closed without verified per-request replay fixture."""
import hashlib
import importlib.util
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    "c2_prompt_diet_estimate", os.path.join(ROOT, "tools", "c2_prompt_diet_estimate.py"))
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)


def _mklog(root, rel, data=b"replay-log"):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def _fixture(c1_root, *, p1_passed=False, p0_passed=True, mutate=None):
    h0 = _mklog(c1_root, "p0.log")
    h1 = _mklog(c1_root, "p1.log")
    tasks = []
    for i, t in enumerate(mod.TASKS):
        rel = "tasks/%d.log" % i
        h = _mklog(c1_root, rel, ("log-%s" % t).encode())
        tasks.append({
            "task": t,
            "requests": [{"input_tokens_est": 1_000_000}],
            "verifier_tokens": 100_000 if i == 0 else 0,
            "source_log": rel,
            "source_log_sha256": h,
        })
    fx = {
        "schema_version": mod.SCHEMA_VERSION,
        "harness_commit": "0123456789abcdef0123456789abcdef01234567",
        "profiles": {
            "P0_baseline_off": {"passed": p0_passed, "source_log": "p0.log",
                                "source_log_sha256": h0},
            "P1_abc_noE_noMainCap": {"passed": p1_passed, "source_log": "p1.log",
                                     "source_log_sha256": h1},
            "P2_release_allowed": {"profile": "R2-Route-E", "passed": True,
                                   "tasks": tasks},
        },
    }
    if mutate:
        mutate(fx)
    return fx


def test_without_fixture_fails_closed_and_never_lowers_gate(tmp_path):
    d = mod.estimate(c1_root=str(tmp_path),
                     fixture_path=os.path.join(str(tmp_path), "replay_fixture.json"))
    assert d["gate_per_task"] == 3_000_000
    assert d["gate_lowered"] is False and d["live_run"] is False
    assert d["pass"] is False and d["status"] == "insufficient_evidence"
    assert "hard-coded f/g" in d["reason"]


def test_p1_must_be_recorded_as_fail(tmp_path):
    fx = _fixture(tmp_path, p1_passed=True)
    p = tmp_path / "replay_fixture.json"
    p.write_text(json.dumps(fx), encoding="utf-8")
    d = mod.estimate(c1_root=str(tmp_path), fixture_path=str(p))
    assert d["pass"] is False and "P1" in d["reason"]


def test_p0_must_be_recorded_as_pass(tmp_path):
    fx = _fixture(tmp_path, p0_passed=False)
    p = tmp_path / "replay_fixture.json"
    p.write_text(json.dumps(fx), encoding="utf-8")
    d = mod.estimate(c1_root=str(tmp_path), fixture_path=str(p))
    assert d["pass"] is False and "P0" in d["reason"]


def test_valid_fixture_passes_with_115_safety(tmp_path):
    fx = _fixture(tmp_path)
    p = tmp_path / "replay_fixture.json"
    p.write_text(json.dumps(fx), encoding="utf-8")
    d = mod.estimate(c1_root=str(tmp_path), fixture_path=str(p))
    # 1.0M * 1.15 + 0.1M = 1.25M <= 3M
    assert d["profiles"][0]["release_upper"] == 1_250_000
    assert d["profiles"][1]["release_upper"] == 1_150_000
    assert d["pass"] is True and d["status"] == "pass"
    assert d["evidence_integrity"] == "verified_source_logs"
    assert d["fixture_sha256"] == hashlib.sha256(p.read_bytes()).hexdigest()


def test_source_log_hash_mismatch_fails_closed(tmp_path):
    fx = _fixture(tmp_path, mutate=lambda f: f["profiles"]["P2_release_allowed"]["tasks"][0].update(
        {"source_log_sha256": "0" * 64}))
    p = tmp_path / "replay_fixture.json"
    p.write_text(json.dumps(fx), encoding="utf-8")
    d = mod.estimate(c1_root=str(tmp_path), fixture_path=str(p))
    assert d["pass"] is False
    assert d["evidence_integrity"] == "unverified"
    assert "sha256 mismatch" in d["reason"]


def test_source_log_missing_fails_closed(tmp_path):
    fx = _fixture(tmp_path, mutate=lambda f: f["profiles"]["P2_release_allowed"]["tasks"][1].update(
        {"source_log": "missing.log"}))
    p = tmp_path / "replay_fixture.json"
    p.write_text(json.dumps(fx), encoding="utf-8")
    d = mod.estimate(c1_root=str(tmp_path), fixture_path=str(p))
    assert d["pass"] is False
    assert d["evidence_integrity"] == "unverified"
    assert "not found" in d["reason"]
