"""P1-84: task-limited hard-cap final gate for the municipal witness-test
package self-check (restores the P1-83 gate pattern for solar-witness)."""
import asyncio
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import serve  # noqa: E402
import test_fixes_p1_79_solar_witness_package_selfcheck as base  # noqa: E402
import test_fixes_p1_83_les_mesh_resolution_selfcheck as les  # noqa: E402


SOLAR_INSTRUCTION = base.SOLAR_WITNESS_FAILED_INSTRUCTION
CLEAN_PACKAGE = base.CLEAN_MEMO_FIXTURE


def _dirty_package():
    finding = base.CLEAN_FINDINGS["C_SOLAR_WITNESS_SCOPE_WITHDRAWAL"]
    return CLEAN_PACKAGE.replace(
        finding,
        "2. Scope: all arrays remain in scope for the batch.")


DIRTY_PACKAGE = _dirty_package()


def _codes(text):
    return [d.split(":", 1)[0]
            for d in serve.solar_witness_package_selfcheck_defects(text)]


async def _async(value):
    return value


def _agent(instruction=SOLAR_INSTRUCTION, package_text=CLEAN_PACKAGE,
           logs=None, collect=None):
    """Synthetic Agent for the P1-84 solar-witness final-gate tests."""
    a = serve.Agent.__new__(serve.Agent)
    a.messages = []
    a.finish_margin = 60
    a.conv_cap = 3
    a.conv_rounds = 3
    a.conv_trigger = ""
    a.conv_hard_trigger = "guard"
    a.convergence = True
    a.hc_round = 0
    a.hc_pass = False
    a.verify_fails = 0
    a.cum_prompt_tokens = 0
    a.cum_completion_tokens = 0
    a.hc_last = {}
    a.hc_log = []
    a.hc_defer_repair = False
    a.hc_defer_digest = ""
    a.hc_defer_waiting_model = False
    a._incomplete_final_nudges = 0
    a._cap_finish_nudges = 0
    a._cap_finish_digest = ""
    a.bits = 0
    a.ledger = None
    a._da_cache = {}
    a.hc_snapshot = None
    a.hc_probe = None
    a._verifier_hc_unknown = False
    a.logs = logs if logs is not None else []

    async def log(msg):
        a.logs.append(msg)

    async def save():
        return None

    async def finish(_why):
        return "Delivered the package."

    async def ifc(_text, _left):
        return "none"

    async def syntax():
        return None

    async def default_collect(include_da=False):
        return package_text, ["/filesystem/Municipal_Witness_Test_Package.docx"]

    a.session = types.SimpleNamespace(
        instruction=instruction,
        time_left=lambda: 600,
        log=log,
        final_message="",
    )
    a.finish = finish
    a.gate_ifc_unresolved_final = ifc
    a._latest_python_syntax_error = syntax
    a.collect_audit_text = collect or default_collect
    a.state_line = lambda: "[state]"
    a.save_hc_state = save
    a._hc_hard_cap_status = lambda: (True, "prompt hard cap")
    a.incomplete_final_candidate = lambda _text: ""

    async def _metrics():
        return None

    a._log_p158_metrics_once = _metrics
    return a


def test_fixture_and_scope_of_p1_84_gate():
    assert serve._task_needs_solar_witness_package_selfcheck_hint(
        SOLAR_INSTRUCTION)
    assert serve._task_needs_solar_witness_package_selfcheck_hint(
        base.SOLAR_WITNESS_GENERIC_INSTRUCTION)
    assert not serve._task_needs_solar_witness_package_selfcheck_hint(
        les.LES_MESH_INSTRUCTION)
    assert serve.solar_witness_package_selfcheck_defects(CLEAN_PACKAGE) == []
    assert _codes(DIRTY_PACKAGE) == ["C_SOLAR_WITNESS_SCOPE_WITHDRAWAL"]


def test_clean_package_and_non_solar_task_return_none():
    clean = _agent(package_text=CLEAN_PACKAGE)
    assert asyncio.run(clean._solar_witness_cap_final_selfcheck_gate(
        "summary", 600)) == "none"

    other = _agent(instruction=les.LES_MESH_INSTRUCTION,
                   package_text=DIRTY_PACKAGE)
    assert asyncio.run(other._solar_witness_cap_final_selfcheck_gate(
        "summary", 600)) == "none"

    # The P1-83 les-mesh gate must stay scoped to its own task.
    assert asyncio.run(_agent(package_text=DIRTY_PACKAGE)
                       ._les_mesh_cap_final_selfcheck_gate("summary", 600)
                       ) == "none"


def test_hard_cap_nudges_once_then_rejects_and_gate_is_generic():
    holder = {"text": DIRTY_PACKAGE}
    a = _agent(collect=lambda include_da=False: _async(
        (holder["text"], ["/filesystem/Municipal_Witness_Test_Package.docx"])))

    text, nudged = asyncio.run(
        a.finish_cap_with_nudge("Hard cap reached; delivering current state."))
    assert nudged is True, a.logs
    assert text == "Delivered the package."
    assert a._solar_witness_selfcheck_final_nudges == 1
    assert a.messages[-1]["role"] == "user"
    msg = a.messages[-1]["content"]
    assert "[harness gate] Final answer NOT accepted" in msg
    assert "C_SOLAR_WITNESS_SCOPE_WITHDRAWAL" in msg
    assert "actual Word package file on disk" in msg
    assert "not a working note or direct-answers scratch file" in msg
    assert "one bounded recovery turn" in msg
    assert a.conv_rounds == 2
    assert any("P1-84 solar-witness final gate: hard-cap nudge 1/1" in x
               for x in a.logs)

    # The defect message stays criterion-level and contains no fixture values.
    joined = msg + "\n" + "\n".join(a.logs)
    for leaked in (
        "Alpha Municipal Array", "Beta Energy", "BE-200", "AP-100",
        "six arrays", "five arrays", "withdrew", "07/14/2025",
    ):
        assert leaked not in joined, (leaked, joined)

    # Same dirty package after the bounded recovery turn -> explicit reject.
    text2, nudged2 = asyncio.run(
        a.finish_cap_with_nudge("Hard cap reached; delivering current state."))
    assert nudged2 is False, a.logs
    assert text2 == "Delivered the package."
    assert a._solar_witness_selfcheck_final_rejected is True
    assert any("final not accepted as clean" in x for x in a.logs)


def test_repair_after_nudge_clears_gate_without_rejection():
    holder = {"text": DIRTY_PACKAGE}
    a = _agent(collect=lambda include_da=False: _async(
        (holder["text"], ["/filesystem/Municipal_Witness_Test_Package.docx"])))
    _, nudged = asyncio.run(
        a.finish_cap_with_nudge("Hard cap reached; delivering current state."))
    assert nudged is True
    holder["text"] = CLEAN_PACKAGE
    assert asyncio.run(a._solar_witness_cap_final_selfcheck_gate(
        "summary", 600)) == "none"
    assert getattr(a, "_solar_witness_selfcheck_final_rejected", False) is False


def test_early_finish_marks_dirty_package_rejected():
    dirty = _agent(package_text=DIRTY_PACKAGE)
    out = asyncio.run(dirty.finish_with_plan_only_marker(
        "Time is almost up.", "run_finish_time_low"))
    assert out == "Delivered the package."
    assert dirty._solar_witness_selfcheck_final_rejected is True
    joined = "\n".join(dirty.logs)
    assert "unresolved defects at early finish" in joined
    assert "final not accepted as clean" in joined
    assert "run_finish_time_low" in joined

    clean = _agent(package_text=CLEAN_PACKAGE)
    asyncio.run(clean.finish_with_plan_only_marker(
        "Time is almost up.", "run_finish_time_low"))
    assert getattr(clean, "_solar_witness_selfcheck_final_rejected",
                   False) is False


def test_read_failure_empty_and_low_time_fail_closed():
    async def boom(include_da=False):
        raise RuntimeError("docx corrupt")

    broken = _agent(collect=boom)
    v1 = asyncio.run(broken._solar_witness_cap_final_selfcheck_gate(
        "summary", 600))
    assert v1 == "nudge", (v1, broken.logs)
    assert "C_SOLAR_WITNESS_PACKAGE_READ_FAILED" in broken.messages[-1]["content"]
    v2 = asyncio.run(broken._solar_witness_cap_final_selfcheck_gate(
        "summary", 600))
    assert v2 == "reject"
    assert broken._solar_witness_selfcheck_final_rejected is True

    empty = _agent(collect=lambda include_da=False: _async(("   ", [])))
    v3 = asyncio.run(empty._solar_witness_cap_final_selfcheck_gate(
        "summary", 600))
    assert v3 == "nudge"
    assert "C_SOLAR_WITNESS_PACKAGE_EMPTY" in empty.messages[-1]["content"]
    v4 = asyncio.run(empty._solar_witness_cap_final_selfcheck_gate(
        "summary", 600))
    assert v4 == "reject"
    assert empty._solar_witness_selfcheck_final_rejected is True

    # Low time skips the nudge and rejects immediately (fail-closed).
    low = _agent(package_text=DIRTY_PACKAGE)
    v5 = asyncio.run(low._solar_witness_cap_final_selfcheck_gate(
        "summary", 10))
    assert v5 == "reject"
    assert low._solar_witness_selfcheck_final_rejected is True
    assert getattr(low, "_solar_witness_selfcheck_final_nudges", 0) == 0


def test_live_selfcheck_remains_precise_for_clean_variants():
    # P1-84 must not loosen or double-count existing P1-79/81/82 criteria.
    release = base.CLEAN_FINDINGS["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    bad_release = (
        "3. Release list: no in-scope array has a signed Standards "
        "Engineering waiver disposition. Once signed, the System Operations "
        "Center can release the carried arrays."
    )
    mutated = CLEAN_PACKAGE.replace(release, bad_release)
    assert _codes(mutated) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert serve.solar_witness_package_selfcheck_defects(CLEAN_PACKAGE) == []


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
    print("ok")