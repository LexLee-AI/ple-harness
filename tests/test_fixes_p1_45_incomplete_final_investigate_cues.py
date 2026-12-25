"""P1-45: investigate-class incomplete-final cues (AK kit1 data-center).

Evidence (batch AK kit1 data-center, 14-step self-stop, notes stop=done):
final message is exactly 136 B:
  "Now let me read the existing model and understand the full requirements.
   Let me also check the oracle client and example more carefully."
The old period-terminated cue regex in incomplete_final_candidate only knew
edit verbs (fix/rewrite/write/...), so P1-31/42/43 did not fire on read/check/
examine/inspect/verify/analyze/review/look at/understand plans.
"""
import asyncio
import os
import sys
import types

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402

FINAL_136B = (
    "Now let me read the existing model and understand the full requirements. "
    "Let me also check the oracle client and example more carefully."
)
assert len(FINAL_136B.encode("utf-8")) == 136


def _agent():
    a = serve.Agent.__new__(serve.Agent)
    a.messages = []
    a.finish_margin = 60
    logs = []

    async def log(msg):
        logs.append(msg)

    a.session = types.SimpleNamespace(time_left=lambda: 600, log=log)
    a.state_line = lambda: "[state] bits=deliverable"
    a.logs = logs
    return a


def test_ak_kit1_136b_final_is_incomplete_candidate():
    a = serve.Agent.__new__(serve.Agent)
    frag = a.incomplete_final_candidate(FINAL_136B)
    assert frag, "AK kit1 136B investigation plan must be detected"
    assert frag == FINAL_136B[4:], repr(frag)
    assert "read the existing model" in frag
    assert "Let me also check the oracle client" in frag


def test_investigate_cues_detected_in_period_terminated_plans():
    a = serve.Agent.__new__(serve.Agent)
    for s in (
        "Let me read the existing model and understand the requirements.",
        "Let me check the oracle client and example more carefully.",
        "Let me examine the current model errors.",
        "Let me inspect the schema and generated entities.",
        "Let me verify the result against the oracle.",
        "Let me analyze the failure cause first.",
        "Let me review the existing output before editing.",
        "Let me look at the example file first.",
        "Let me understand the full requirements first.",
        "I'll investigate the duplicate IDs.",
        "I should check line 16.",
        "Let me carefully inspect the placement values.",
        "Next I will look at the schema errors.",
        "Now let me explore the model structure.",
    ):
        frag = a.incomplete_final_candidate(s)
        assert frag, s
        assert "Let me know" not in frag


def test_summary_and_let_me_know_negatives_stay_quiet():
    a = serve.Agent.__new__(serve.Agent)
    for s in (
        "Delivered submission/model.ifc; all checks passed.",
        "Summary: fixed the placement and reran the probe; rc=0.",
        "All checks passed. Let me know if you need anything else.",
        "You can let me know your preferred format.",
        "Let me summarize what was delivered.",
        "Let me summarize the findings: all checks passed.",
        "Let me summarize:",
        "Let me know:",
        "Let me explain:",
        "Let me explain the result.",
        "The model is complete. No further action is needed.",
        "The verifier now sees rc=0; I will note this in the memo.",
        "",
    ):
        assert a.incomplete_final_candidate(s) == "", s


def test_136b_final_triggers_one_bounded_nudge():
    a = _agent()
    assert asyncio.run(a.nudge_incomplete_final(
        FINAL_136B, 600, limit=1)) is True
    assert getattr(a, "_incomplete_final_nudges", 0) == 1
    assert len(a.messages) == 1
    content = a.messages[0]["content"]
    assert content.startswith("[harness gate]")
    assert "stopped mid-plan" in content
    assert "read the existing model" in content
    assert "Let me also check the oracle client" in content
    assert a.logs and "incomplete final answer nudge #1" in a.logs[0], a.logs
    # Bounded: same self-stop again with the limit consumed does not loop.
    assert asyncio.run(a.nudge_incomplete_final(
        FINAL_136B, 600, limit=1)) is False
    assert len(a.messages) == 1
    assert a._incomplete_final_nudges == 1

    # Normal final summaries never consume a nudge.
    b = _agent()
    for s in (
        "Delivered submission/model.ifc; all checks passed.",
        "All checks passed. Let me know if you need anything else.",
        "Let me summarize the deliverables and results.",
    ):
        assert asyncio.run(b.nudge_incomplete_final(s, 600)) is False, s
    assert not b.messages and not b.logs
    assert getattr(b, "_incomplete_final_nudges", 0) == 0

    # Low remaining time: finish path takes priority, no nudge.
    c = _agent()
    c.session = types.SimpleNamespace(time_left=lambda: 30, log=lambda m: None)
    assert asyncio.run(c.nudge_incomplete_final(FINAL_136B, 30)) is False
    assert not c.messages


def main():
    test_ak_kit1_136b_final_is_incomplete_candidate()
    test_investigate_cues_detected_in_period_terminated_plans()
    test_summary_and_let_me_know_negatives_stay_quiet()
    test_136b_final_triggers_one_bounded_nudge()
    print("ok")


if __name__ == "__main__":
    main()