"""P1-45: investigate-class incomplete-final cues (AK kit1 data-center).

Evidence (batch AK kit1 data-center, 14-step self-stop, notes stop=done):
final message is exactly 136 B:
  "Now let me read the existing model and understand the full requirements.
   Let me also check the oracle client and example more carefully."
The old period-terminated cue regex in incomplete_final_candidate only knew
edit verbs (fix/rewrite/write/...), so P1-31/42/43 did not fire on read/check/
examine/inspect/verify/analyze/review/look at/understand plans.

QA R203b:
  B1 - default production call path must bound investigation plans to ONE
       nudge (separate counter), while P1-31 edit plans keep 2 nudges;
  B2 - colon summary headings with adverbs / Chinese summary verbs must not
       trigger;
  B3 - investigation-only plans need a short/completed-summary guard so
       "All checks passed. Let me verify: 5 zones, 12 spaces, 0 errors."
       does not consume a nudge.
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

B3_COMPLETED_SUMMARIES = (
    "All checks passed. Let me verify: 5 zones, 12 spaces, 0 errors.",
    "Let me quickly review the final numbers: all 5 zones pass.",
    "The model is complete. Let me read the final report: all constraints "
    "satisfied.",
    "Saved output/model.ifc (39,312 bytes) and validation passed. Let me "
    "verify the final digest.",
    "The deliverable was updated at output/model.ifc. Let me check the final "
    "schema.",
    "Validation passed. Let me verify the output.",
    "The report is ready. Let me review the final numbers.",
)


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
    frag, kind = a._incomplete_final_match(FINAL_136B)
    assert kind == "investigation", kind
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
        frag, kind = a._incomplete_final_match(s)
        assert frag, s
        assert kind == "investigation", (s, kind)
        assert "Let me know" not in frag


def test_edit_and_repair_plans_keep_edit_kind():
    a = serve.Agent.__new__(serve.Agent)
    for s in (
        "Let me rewrite:",
        "Now I understand the API. Let me rewrite the entire solution.py:",
        "Let me investigate and fix.",
        "Let me check the remaining errors and fix them.",
        "Let me investigate the duplicate IDs and fix them.",
        "I'll check the schema errors and fix them.",
        "Now I understand the issue. Let me fix this.",
        "好的，让我重写：",
        "我来修复这个问题。",
    ):
        frag, kind = a._incomplete_final_match(s)
        assert frag, s
        assert kind == "edit", (s, kind)
    # A dangling investigation colon plan still triggers (bounded 1).
    for s in ("Let me check:", "Let me verify:"):
        frag, kind = a._incomplete_final_match(s)
        assert frag, s
        assert kind == "investigation", (s, kind)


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
        # R203b B2: adverbs before a summary verb and Chinese headings.
        "Let me also summarize:",
        "Let me briefly summarize the key results:",
        "Let me quickly explain:",
        "Let me now summarize:",
        "Let me briefly recap:",
        "让我总结一下：",
        "让我解释：",
        "让我确认：",
        "让我先总结一下：",
        "让我简单说明：",
        "Let me please summarize:",
        "让我简单地总结一下：",
        "让我总结一下。",
        "让我解释一下。",
        # R203b B3: completed summaries with investigation-sounding cues.
        *B3_COMPLETED_SUMMARIES,
        "The model is complete. No further action is needed.",
        "The verifier now sees rc=0; I will note this in the memo.",
        "",
    ):
        assert a.incomplete_final_candidate(s) == "", s


def test_investigation_short_guard_suppresses_long_and_completed_finals():
    a = serve.Agent.__new__(serve.Agent)
    # Investigation-only candidates are bounded to short final replies.
    long_plan = "Now let me read the existing model. " + "details " * 60
    assert a.incomplete_final_candidate(long_plan) == ""
    # Edit plans are not subject to the short investigation guard.
    assert a.incomplete_final_candidate(
        "Let me rewrite the entire solution.py:") != ""


def test_default_path_investigation_one_nudge_edit_keeps_two():
    # R203b B1: no manual limit/counter — the production call shape.
    a = _agent()
    assert asyncio.run(a.nudge_incomplete_final(FINAL_136B, 600)) is True
    assert a._incomplete_final_investigation_nudges == 1
    assert getattr(a, "_incomplete_final_nudges", 0) == 0
    assert len(a.messages) == 1
    content = a.messages[0]["content"]
    assert content.startswith("[harness gate]")
    assert "stopped mid-plan" in content
    assert "read the existing model" in content
    assert "Let me also check the oracle client" in content
    assert a.logs and "incomplete final answer nudge #1" in a.logs[0], a.logs
    # Second identical self-stop through the same default path is NOT nudged.
    assert asyncio.run(a.nudge_incomplete_final(FINAL_136B, 600)) is False
    assert len(a.messages) == 1
    assert a._incomplete_final_investigation_nudges == 1
    assert getattr(a, "_incomplete_final_nudges", 0) == 0

    # P1-31 edit plans get the bounded INCOMPLETE_FINAL_NUDGES default budget.
    b = _agent()
    edit_msg = "Now I understand the API. Let me rewrite the entire solution.py:"
    for _ in range(serve.INCOMPLETE_FINAL_NUDGES):
        assert asyncio.run(b.nudge_incomplete_final(edit_msg, 600)) is True
    assert asyncio.run(b.nudge_incomplete_final(edit_msg, 600)) is False
    assert b._incomplete_final_nudges == serve.INCOMPLETE_FINAL_NUDGES
    assert len(b.messages) == serve.INCOMPLETE_FINAL_NUDGES

    # "restore" is an edit verb (2027-01-02 data-center/lv early-stop fix).
    r = _agent()
    assert asyncio.run(r.nudge_incomplete_final(
        "I see the issue - I over-simplified the files. Let me restore the full, correct content:",
        600)) is True
    assert r._incomplete_final_nudges == 1

    # Investigate-and-fix repair plans are edit-kind too.
    c = _agent()
    for _ in range(serve.INCOMPLETE_FINAL_NUDGES):
        assert asyncio.run(c.nudge_incomplete_final(
            "Let me investigate and fix.", 600)) is True
    assert asyncio.run(c.nudge_incomplete_final(
        "Let me investigate and fix.", 600)) is False
    assert c._incomplete_final_nudges == serve.INCOMPLETE_FINAL_NUDGES


def test_explicit_limit_and_negatives_and_low_time():
    # Explicit limit=1 still works (and uses the caller-provided counter).
    d = _agent()
    assert asyncio.run(d.nudge_incomplete_final(
        FINAL_136B, 600, limit=1)) is True
    assert asyncio.run(d.nudge_incomplete_final(
        FINAL_136B, 600, limit=1)) is False
    assert d._incomplete_final_nudges == 1
    assert len(d.messages) == 1

    # Normal final summaries / B2 / B3 negatives never consume a nudge.
    b = _agent()
    for s in (
        "Delivered submission/model.ifc; all checks passed.",
        "All checks passed. Let me know if you need anything else.",
        "Let me summarize the deliverables and results.",
        "Let me also summarize:",
        "Let me briefly summarize the key results:",
        "Let me quickly explain:",
        "Let me now summarize:",
        "Let me briefly recap:",
        "让我总结一下：",
        "让我解释：",
        "让我确认：",
        "Let me please summarize:",
        "让我简单地总结一下：",
        "让我总结一下。",
        "让我解释一下。",
        *B3_COMPLETED_SUMMARIES,
    ):
        assert asyncio.run(b.nudge_incomplete_final(s, 600)) is False, s
    assert not b.messages and not b.logs
    assert getattr(b, "_incomplete_final_nudges", 0) == 0
    assert getattr(b, "_incomplete_final_investigation_nudges", 0) == 0

    # Low remaining time: finish path takes priority, no nudge/counter.
    c = _agent()
    c.session = types.SimpleNamespace(time_left=lambda: 30, log=lambda m: None)
    assert asyncio.run(c.nudge_incomplete_final(FINAL_136B, 30)) is False
    assert not c.messages
    assert getattr(c, "_incomplete_final_investigation_nudges", 0) == 0


def test_r203c_colon_variants_and_colon_false_suppression():
    a = serve.Agent.__new__(serve.Agent)
    for s in (
        "I'll check:",
        "I'll inspect the schema:",
        "Let's verify:",
        "I should check:",
        "让我检查：",
    ):
        frag, kind = a._incomplete_final_match(s)
        assert frag, s
        assert kind == "investigation", (s, kind)
        agent = _agent()
        assert asyncio.run(agent.nudge_incomplete_final(s, 600)) is True
        assert agent._incomplete_final_investigation_nudges == 1
        assert getattr(agent, "_incomplete_final_nudges", 0) == 0
        assert asyncio.run(agent.nudge_incomplete_final(s, 600)) is False
        assert len(agent.messages) == 1
    for s in ("I'll rewrite:", "Let me rewrite:"):
        frag, kind = a._incomplete_final_match(s)
        assert frag, s
        assert kind == "edit", (s, kind)
        agent = _agent()
        for _ in range(serve.INCOMPLETE_FINAL_NUDGES):
            assert asyncio.run(agent.nudge_incomplete_final(s, 600)) is True
        assert asyncio.run(agent.nudge_incomplete_final(s, 600)) is False
        assert agent._incomplete_final_nudges == serve.INCOMPLETE_FINAL_NUDGES
    # URL / time / ratio colons must not suppress a legitimate short plan.
    for s in (
        "Let me check https://example.com/model.ifc and then continue.",
        "Let me check the 1:2 ratio before continuing.",
        "Let me check the schema at 10:30 and continue.",
    ):
        frag, kind = a._incomplete_final_match(s)
        assert frag, s
        assert kind == "investigation", (s, kind)


def test_r203c_deliverable_state_guard():
    # A deliverable created or modified after the task-start baseline means
    # the model has delivered work; do not treat its summary as a plan.
    a = _agent()
    a._p145_deliverable_baseline = {"/ws/output/model.ifc": (1098, 100.0)}

    async def snap_updated():
        return {"/ws/output/model.ifc": (39312, 200.0)}

    a._p145_snapshot_deliverables = snap_updated
    assert asyncio.run(a.nudge_incomplete_final(FINAL_136B, 600)) is False
    assert not a.messages
    assert getattr(a, "_incomplete_final_investigation_nudges", 0) == 0
    # ... but a colon-terminated verification plan with NO result details is
    # still unfinished, even when a deliverable was just updated (lv-cable
    # 2027-01-02 ended at 'Now let me verify all deliverables are correct:').
    d = _agent()
    d._p145_deliverable_baseline = {"/ws/output/submission.zip": (1000, 100.0)}

    async def snap_updated2():
        return {"/ws/output/submission.zip": (30000, 200.0)}

    d._p145_snapshot_deliverables = snap_updated2
    colon_plan = "All ZIP issues fixed. Now let me verify all deliverables are correct:"
    assert asyncio.run(d.nudge_incomplete_final(colon_plan, 600)) is True
    assert d.messages and "stopped mid-plan" in d.messages[0]["content"]

    # Unchanged stale model file (mtime unchanged from baseline): no
    # deliverable was produced, so the bounded investigation nudge applies.
    b = _agent()
    b._p145_deliverable_baseline = {"/ws/output/model.ifc": (1098, 100.0)}

    async def snap_unchanged():
        return {"/ws/output/model.ifc": (1098, 100.0)}

    b._p145_snapshot_deliverables = snap_unchanged
    assert asyncio.run(b.nudge_incomplete_final(FINAL_136B, 600)) is True
    assert b._incomplete_final_investigation_nudges == 1
    assert asyncio.run(b.nudge_incomplete_final(FINAL_136B, 600)) is False

    # No deliverable at all: no deliverable was produced -> allow nudge.
    c = _agent()

    async def snap_empty():
        return {}

    c._p145_snapshot_deliverables = snap_empty
    assert asyncio.run(c.nudge_incomplete_final(FINAL_136B, 600)) is True
    assert c._incomplete_final_investigation_nudges == 1


def main():
    test_ak_kit1_136b_final_is_incomplete_candidate()
    test_investigate_cues_detected_in_period_terminated_plans()
    test_edit_and_repair_plans_keep_edit_kind()
    test_summary_and_let_me_know_negatives_stay_quiet()
    test_investigation_short_guard_suppresses_long_and_completed_finals()
    test_default_path_investigation_one_nudge_edit_keeps_two()
    test_explicit_limit_and_negatives_and_low_time()
    test_r203c_colon_variants_and_colon_false_suppression()
    test_r203c_deliverable_state_guard()
    print("ok")


if __name__ == "__main__":
    main()