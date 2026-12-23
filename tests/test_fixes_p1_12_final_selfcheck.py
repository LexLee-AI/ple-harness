import inspect, os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve


def _agent(bits=None, conv=False, deliverables=None, left=600):
    a = serve.Agent.__new__(serve.Agent)
    a.bits = serve.BIT_DELIVERABLE if bits is None else bits
    a.convergence = conv
    a.deliverables = ["output/submission.zip"] if deliverables is None else deliverables
    a.final_selfcheck_done = False
    a.session = types.SimpleNamespace(time_left=lambda: left)
    return a


def test_selfcheck_eligible_once_and_scope():
    a = _agent()
    assert a.final_selfcheck_eligible("final answer") is True
    a.final_selfcheck_done = True  # second time never again
    assert a.final_selfcheck_eligible("final answer") is False
    # convergence never triggers the nudge
    assert _agent(conv=True).final_selfcheck_eligible("final") is False
    # deliverable gate not passed yet -> no nudge
    assert _agent(bits=0).final_selfcheck_eligible("final") is False
    # empty text -> no nudge
    assert _agent().final_selfcheck_eligible("  ") is False
    # no deliverables contract -> still eligible after gate (checks/rubric)
    assert _agent(deliverables=[]).final_selfcheck_eligible("final") is True
    # little time left -> do not cost another round
    assert _agent(left=30).final_selfcheck_eligible("final") is False
    # rubric task (no deliverable bit requirement besides contract) works too
    old = serve.FINAL_SELFCHECK_ENABLED
    serve.FINAL_SELFCHECK_ENABLED = False
    try:
        assert _agent().final_selfcheck_eligible("final") is False
    finally:
        serve.FINAL_SELFCHECK_ENABLED = old


def test_run_loop_wires_nudge_before_acceptance():
    src = inspect.getsource(serve.Agent.run)
    i = src.find("if self.final_selfcheck_eligible(text):")
    assert i >= 0
    tail = src[i:i + 600]
    assert "FINAL_SELFCHECK_PROMPT" in tail and "final_selfcheck_done = True" in tail
    assert "continue" in tail
    # the acceptance return comes after the nudge
    assert src.find("return text or self.session.final_message", i) > i
    for phrase in ("Every question", "Negative or conditional", "unit", "file name"):
        assert phrase in serve.FINAL_SELFCHECK_PROMPT


def test_p1_26_negative_evidence_contract():
    p = serve.FINAL_SELFCHECK_PROMPT
    assert len(p) <= 900, len(p)  # keep the one-shot nudge compact
    for phrase in (
        "both values", "doc/clause", "which governs", "effect",
        "inconclusive", "no record", "outstanding", "rejected",
        "not performed", "PASS/Approve/verified", "decision word",
        "governing clause", "what would change it", "cannot/not met",
        "never soften to could", "not/no/cannot", "superseded", "discrepancy",
    ):
        assert phrase in p, phrase
    c = serve.DIRECT_ANSWERS_CONTRACT
    for phrase in (
        "BOTH conflicting values", "dates / revision numbers", "document + clause/page",
        "which governs", "effect on the answer", "Never cite only one side",
        "inconclusive", "no record", "outstanding", "rejected", "not performed",
        "never report an unclosed item as PASS / Approve / verified",
        "decision word", "governing clause", "what would change the conclusion",
        "cannot / not met", "never soften it to could",
        "negative / pending terms", "not, no, cannot", "pending, superseded, discrepancy",
    ):
        assert phrase in c, phrase


if __name__ == "__main__":
    test_selfcheck_eligible_once_and_scope()
    test_run_loop_wires_nudge_before_acceptance()
    test_p1_26_negative_evidence_contract()
    print("ok")
