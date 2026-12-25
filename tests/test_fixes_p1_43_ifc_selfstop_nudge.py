"""P1-43: bounded IFC self-stop continuation nudge after an early final.

Evidence: AE 51731172787 / data-center 17832680032 (data-center-site-model).
The run stopped at 136 steps / 9,060,416 prompt tokens (below the 12,000,000
hard cap) with the 174-byte final
  "Good progress! The main remaining issues are: (1) 81 lines missing `);` at
   end, (2) duplicate entity IDs, (3) GlobalIds using a different pattern.
   Let me investigate and fix."
while model.ifc was 9,431 bytes / 140 lines with 6 duplicate entity IDs,
18 bad GlobalIds, 12 duplicate GUIDs, 4 ObjectPlacement type errors,
3 RelatingPropertyDefinition errors, 2 WR41 spatial orphans and 52
ifcopenshell schema issues (grader: EXTRACTION_FAILED 6x no_body).

Covered here:
  - the real data-center final is recognised by incomplete_final_candidate
    (period-terminated "Let me investigate/fix/check..." without a colon);
  - a final arriving with IFC hard issues unresolved gets a bounded
    continuation nudge and records nudge count + digest changed/unchanged;
  - repeating the self-stop with an unchanged digest logs an explicit stop
    and ends (no infinite nudge);
  - digest change allows a second bounded nudge, then budget exhaustion stops;
  - hard cap / low time / exhausted nudge budget never nudge;
  - clean IFC finals and ordinary non-IFC tasks never trigger the IFC gate.
"""
import asyncio
import copy
import json
import os
import sys
import types

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402

FIXTURE = os.path.join(
    ROOT, "tests", "fixtures", "p1_43_datacenter_selfstop_excerpt.json")


def _fixture():
    with open(FIXTURE, encoding="utf-8") as fh:
        return json.load(fh)


def _snap_unresolved(sha="a" * 64):
    return {
        "files": {
            "model.ifc": {
                "base": "model.ifc",
                "ext": ".ifc",
                "size": 9431,
                "sha256": sha,
                "ifc_header_ok": True,
                "ifc_step_body": True,
                "ifc_has_endsec": True,
                "ifc_has_end_iso": True,
                "ifc_entities": 125,
                "ifc_dup_entity_id_n": 6,
                "ifc_dup_entity_ids": [39, 44, 45, 46, 47, 55],
                "ifc_guid_bad": 18,
                "ifc_guid_dup": 12,
                "ifc_object_placement_type_n": 4,
                "ifc_rel_pset_bad": 3,
                "ifc_spatial_orphans_n": 2,
                "ifc_buildings": 6,
                "ifc_building_bodies": 6,
                "ifc_geom_entities": 5,
                "ifc_eas": 5,
                "ifc_project_units_ok": True,
                "ifc_length_unit_ok": True,
                "ifs_available": True,
                "ifs_issues": 52,
            }
        }
    }


def _snap_changed(sha="b" * 64):
    snap = _snap_unresolved(sha=sha)
    rec = snap["files"]["model.ifc"]
    rec["size"] = 9432
    rec["ifc_guid_bad"] = 10
    rec["ifs_issues"] = 40
    return snap


def _snap_clean(sha="c" * 64):
    return {
        "files": {
            "model.ifc": {
                "base": "model.ifc",
                "ext": ".ifc",
                "size": 9000,
                "sha256": sha,
                "ifc_header_ok": True,
                "ifc_step_body": True,
                "ifc_has_endsec": True,
                "ifc_has_end_iso": True,
                "ifc_entities": 120,
                "ifc_dup_entity_id_n": 0,
                "ifc_guid_bad": 0,
                "ifc_guid_dup": 0,
                "ifc_object_placement_type_n": 0,
                "ifc_rel_pset_bad": 0,
                "ifc_spatial_orphans_n": 0,
                "ifc_buildings": 6,
                "ifc_building_bodies": 6,
                "ifc_geom_entities": 10,
                "ifc_eas": 6,
                "ifc_project_units_ok": True,
                "ifc_length_unit_ok": True,
                "ifs_available": True,
                "ifs_issues": 0,
            }
        }
    }


def _agent(snap, defects=None, left=600, margin=60,
           cum_prompt_tokens=0, trigger=""):
    """Synthetic Agent partial state with the real save_hc_state()."""
    a = serve.Agent.__new__(serve.Agent)
    a.messages = []
    a.finish_margin = margin
    a.hc_snapshot = snap
    a.hc_probe = None
    ds = list(defects or [])
    a.hc_last = {
        "round": 1,
        "defects": ds,
        "codes": [d.split(":", 1)[0] for d in ds],
    }
    a.hc_round = 1
    a.hc_pass = False
    a.hc_log = []
    a.conv_cap = 30
    a.conv_rounds = 0
    a.conv_trigger = "soft"
    a.conv_hard_trigger = trigger
    a.convergence = True
    a.verify_fails = 0
    a.cum_prompt_tokens = cum_prompt_tokens
    a.cum_completion_tokens = 0
    a.total_tokens = cum_prompt_tokens
    a.bits = 0
    a.ledger = None
    a._da_cache = {}
    a._ifc_selfstop_nudges = 0
    a._ifc_selfstop_digest = ""
    a._ifc_selfstop_digest_prev = ""
    a._ifc_selfstop_digest_now = ""
    a._ifc_selfstop_digest_changed = None
    a._ifc_selfstop_outcome = ""
    a._ifc_selfstop_issues = []
    a._ifc_selfstop_probe = {}
    a.deliverables = ["submission/model.ifc"]
    logs, state = [], {}

    async def log(msg):
        logs.append(msg)

    async def write_state(name, text):
        state[name] = json.loads(text)

    a.session = types.SimpleNamespace(
        time_left=lambda: left, log=log, final_message="")
    a.write_state = write_state
    a.state_line = lambda: "[state] bits=deliverable"
    a.logs = logs
    a.state = state
    return a


def test_fixture_and_datacenter_final_detector():
    fx = _fixture()
    assert fx["task_id"] == "51731172787"
    assert fx["log_id"] == "17832680032"
    assert fx["trajectory_steps"] == 136
    assert fx["hard_cap_prompt_tokens"] == 12000000
    assert fx["prompt_tokens"] == 9060416 < fx["hard_cap_prompt_tokens"]
    assert fx["below_hard_cap"] is True
    assert fx["observed_ifc_selfstop_nudges"] == 0
    final = fx["final_message"]
    assert len(final.encode("utf-8")) == fx["final_message_bytes"] == 174
    assert fx["trajectory_final_step"]["step_id"] == 136
    assert fx["trajectory_final_step"]["message"] == final
    mi = fx["model_ifc"]
    assert mi["bytes"] == 9431 and mi["lines"] == 140
    assert mi["ifc_dup_entity_id_n"] == 6
    assert mi["ifc_guid_bad"] == 18 and mi["ifc_guid_dup"] == 12
    assert mi["ifc_object_placement_type_n"] == 4
    assert mi["ifc_rel_pset_bad"] == 3
    assert mi["ifc_spatial_orphans_n"] == 2
    assert mi["ifs_issues"] == 52
    assert mi["entity_counts"]["IFCWALL"] == 0
    assert mi["entity_counts"]["IFCSLAB"] == 0
    assert mi["entity_counts"]["IFCSPACE"] == 0
    assert mi["entity_counts"]["IFCCOLUMN"] == 0
    assert mi["entity_counts"]["IFCEQUIPMENT"] == 0

    a = serve.Agent.__new__(serve.Agent)
    frag = a.incomplete_final_candidate(final)
    assert frag, "data-center 174B final must be detected as plan-only"
    assert "Let me investigate and fix." in frag, frag
    for s in (
        "Let me investigate and fix.",
        "Let me check the remaining errors and fix them.",
        "Let me investigate the duplicate IDs and fix them.",
        "I'll check the schema errors and fix them.",
    ):
        assert a.incomplete_final_candidate(s), s
    # Genuine conclusion-bearing finals must not be mistaken for a plan.
    for s in (
        "Delivered submission/model.ifc; all 6 duplicate IDs fixed and "
        "schema validation passed.",
        "Summary: fixed the placement and reran the probe; rc=0.",
        "All 3 issues are fixed: 81 missing `);` lines resolved, duplicate "
        "IDs removed, GlobalIds regenerated.",
        "The model is complete. No further action is needed.",
        "All checks passed. Let me know if you need anything else.",
        "You can let me know your preferred format.",
        "The verifier now sees rc=0; I will note this in the memo.",
        "",
    ):
        assert a.incomplete_final_candidate(s) == "", s


def test_ifc_unresolved_final_nudges_and_records_probe_state():
    fx = _fixture()
    a = _agent(_snap_unresolved(), defects=[
        "C_IFC_SCHEMA: `model.ifc` has bad GlobalIds",
        "C_IFC_GEOM: `model.ifc` has geometry defects",
    ])
    status = asyncio.run(
        a.gate_ifc_unresolved_final(fx["final_message"], 600))
    assert status == "nudge", (status, a.logs)
    assert len(a.messages) == 1
    content = a.messages[0]["content"]
    assert content.startswith("[harness gate]")
    assert "stopped mid-plan" in content
    assert "ifc_dup_entity_id_n=6" in content
    assert "ifc_guid_bad=18" in content
    assert "ifc_guid_dup=12" in content
    assert "C_IFC_SCHEMA" in content
    assert "fix the deliverable on disk" in content
    assert "nudge #1/" in content
    assert a._ifc_selfstop_nudges == 1
    assert a._ifc_selfstop_probe["outcome"] == "nudge_1"
    assert a._ifc_selfstop_probe["plan_only"] is True
    assert a._ifc_selfstop_probe["hard_cap_active"] is False
    assert a._ifc_selfstop_probe["digest_changed"] is None
    assert a._ifc_selfstop_probe["digest_changed_label"] == "baseline"
    assert a._ifc_selfstop_digest
    assert any(
        "v4 hc: ifc self-stop probe hard_cap_active=0" in x
        and "nudges=1" in x
        and "digest_changed=baseline" in x
        and "outcome=nudge_1" in x
        for x in a.logs), a.logs
    assert any(
        "ifc self-stop continuation nudge #1/" in x and "outcome=nudge_1" in x
        for x in a.logs), a.logs
    st = a.state["hardchecks.json"]
    assert st["ifc_selfstop_nudges"] == 1, st
    assert st["ifc_selfstop_outcome"] == "nudge_1", st
    assert st["ifc_selfstop_digest_changed"] is None, st
    assert st["ifc_selfstop_hard_cap_active"] is False, st
    assert st["ifc_selfstop_digest_prev"] == a._ifc_selfstop_digest, st
    assert st["ifc_selfstop"]["hard_cap_active"] is False, st["ifc_selfstop"]
    assert st["ifc_selfstop"]["nudges"] == 1, st["ifc_selfstop"]
    assert st["ifc_selfstop"]["digest_changed_label"] == "baseline", st["ifc_selfstop"]
    assert st["ifc_selfstop"]["outcome"] == "nudge_1", st["ifc_selfstop"]
    assert any(x.get("event") == "ifc_selfstop" for x in st["log"]), st["log"]

    # A normal-sounding final is still nudged when the probe says IFC issues
    # remain open; the message then explains issues rather than plan-only.
    b = _agent(_snap_unresolved(), defects=["C_IFC_NO_BODY: `model.ifc` no body"])
    status_b = asyncio.run(b.gate_ifc_unresolved_final(
        "Delivered submission/model.ifc; all checks passed.", 600))
    assert status_b == "nudge"
    assert len(b.messages) == 1
    assert "answered as if the task were done" in b.messages[0]["content"]
    assert "C_IFC_NO_BODY" in b.messages[0]["content"]
    assert b._ifc_selfstop_probe["plan_only"] is False


def test_ifc_selfstop_digest_unchanged_logs_and_stops():
    # Non-plan final ("answered as if done") with unchanged deliverable digest
    # and IFC defects still open: unchanged digest stops as before.  Plan-only
    # finals are covered by P1-47 (they keep their bounded next nudge).
    summary = "Delivered submission/model.ifc; all checks passed."
    a = _agent(_snap_unresolved(), defects=["C_IFC_SCHEMA: bad"])
    assert asyncio.run(
        a.gate_ifc_unresolved_final(summary, 600)) == "nudge"
    assert len(a.messages) == 1
    status = asyncio.run(
        a.gate_ifc_unresolved_final(summary, 600))
    assert status == "stop"
    assert len(a.messages) == 1, "unchanged digest must not add another nudge"
    assert a._ifc_selfstop_nudges == 1
    assert a._ifc_selfstop_probe["outcome"] == "stop_digest_unchanged"
    assert a._ifc_selfstop_probe["digest_changed"] is False
    assert a._ifc_selfstop_probe["digest_changed_label"] == "unchanged"
    assert any(
        "ifc self-stop stop: deliverable digest unchanged after nudge #1" in x
        and "ending now without another nudge" in x
        for x in a.logs), a.logs
    assert any(
        "v4 hc: ifc self-stop probe hard_cap_active=0" in x
        and "nudges=1" in x
        and "digest_changed=unchanged" in x
        and "outcome=stop_digest_unchanged" in x
        for x in a.logs), a.logs
    st = a.state["hardchecks.json"]
    assert st["ifc_selfstop_nudges"] == 1, st
    assert st["ifc_selfstop_digest_changed"] is False, st
    assert st["ifc_selfstop_outcome"] == "stop_digest_unchanged", st
    assert st["ifc_selfstop"]["digest_changed"] is False, st["ifc_selfstop"]


def test_ifc_selfstop_digest_change_then_bounded_budget_exhausted():
    assert serve.IFC_SELFSTOP_NUDGES >= 2, serve.IFC_SELFSTOP_NUDGES
    fx = _fixture()
    a = _agent(_snap_unresolved(), defects=["C_IFC_SCHEMA: bad"])
    assert asyncio.run(
        a.gate_ifc_unresolved_final(fx["final_message"], 600)) == "nudge"
    d1 = a._ifc_selfstop_digest
    a.hc_snapshot = _snap_changed()
    status2 = asyncio.run(
        a.gate_ifc_unresolved_final(fx["final_message"], 600))
    assert status2 == "nudge"
    assert a._ifc_selfstop_nudges == 2
    assert len(a.messages) == 2
    assert a._ifc_selfstop_probe["outcome"] == "nudge_2"
    assert a._ifc_selfstop_probe["digest_changed"] is True
    assert a._ifc_selfstop_probe["digest_changed_label"] == "changed"
    assert a._ifc_selfstop_probe["digest_prev"] != a._ifc_selfstop_probe["digest_now"]
    assert a._ifc_selfstop_digest != d1
    assert any(
        "nudges=2" in x and "digest_changed=changed" in x
        and "outcome=nudge_2" in x
        for x in a.logs), a.logs

    a.hc_snapshot = _snap_changed(sha="d" * 64)
    status3 = asyncio.run(
        a.gate_ifc_unresolved_final(fx["final_message"], 600))
    assert status3 == "stop"
    assert a._ifc_selfstop_nudges == 2
    assert len(a.messages) == 2
    assert a._ifc_selfstop_probe["outcome"] == "stop_budget_exhausted"
    assert any(
        "ifc self-stop stop: nudge budget exhausted (nudges=2, max=2" in x
        and "ending now without another nudge" in x
        for x in a.logs), a.logs
    st = a.state["hardchecks.json"]
    assert st["ifc_selfstop_nudges"] == 2, st
    assert st["ifc_selfstop_outcome"] == "stop_budget_exhausted", st


def test_ifc_selfstop_resolved_after_nudge_records_digest_changed():
    fx = _fixture()
    a = _agent(_snap_unresolved(), defects=["C_IFC_SCHEMA: bad"])
    assert asyncio.run(
        a.gate_ifc_unresolved_final(fx["final_message"], 600)) == "nudge"
    a.hc_snapshot = _snap_clean()
    status = asyncio.run(a.gate_ifc_unresolved_final(
        "Delivered submission/model.ifc; all checks passed.", 600))
    assert status == "none"
    assert len(a.messages) == 1
    assert a._ifc_selfstop_nudges == 1
    assert a._ifc_selfstop_probe["outcome"] == "accepted_clean"
    assert a._ifc_selfstop_probe["digest_changed"] is True
    assert a._ifc_selfstop_probe["digest_changed_label"] == "changed"
    assert any(
        "ifc self-stop resolved after nudge #1" in x
        and "digest_changed=changed" in x for x in a.logs), a.logs
    st = a.state["hardchecks.json"]
    assert st["ifc_selfstop_outcome"] == "accepted_clean", st
    assert st["ifc_selfstop_digest_changed"] is True, st
    assert st["ifc_selfstop_nudges"] == 1, st


def test_unresolved_ifc_normal_looking_final_still_nudged():
    a = _agent(_snap_unresolved(), defects=["C_IFC_SCHEMA: bad"])
    text = ("The IFC model has been written to submission/model.ifc with "
            "walls, slabs and spaces.")
    assert not a.incomplete_final_candidate(text)
    r = asyncio.run(a.gate_ifc_unresolved_final(text, 5000))
    assert r == "nudge"
    assert a._ifc_selfstop_nudges == 1
    assert a._ifc_selfstop_probe["plan_only"] is False
    assert a._ifc_selfstop_probe["outcome"] == "nudge_1"
    assert "answered as if the task were done" in a.messages[-1]["content"]


def test_finish_cap_path_uses_ifc_unresolved_gate():
    fx = _fixture()
    a = _agent(_snap_unresolved(), defects=["C_IFC_SCHEMA: bad"])
    a.conv_cap = 30
    a.conv_rounds = 30

    async def fake_finish(_why):
        return fx["final_message"]

    a.finish = fake_finish
    text, nudged = asyncio.run(
        a.finish_cap_with_nudge("Convergence round budget reached."))
    assert nudged is True
    assert text == fx["final_message"]
    assert a.conv_rounds == 29
    assert len(a.messages) == 2
    assert a.messages[0]["role"] == "assistant"
    assert a.messages[-1]["role"] == "user"
    assert "IFC self-stop continuation nudge #1/" in a.messages[-1]["content"]
    assert a._ifc_selfstop_nudges == 1
    assert a._ifc_selfstop_probe["outcome"] == "nudge_1"


def test_hard_cap_low_time_budget_exhausted_do_not_nudge():
    fx = _fixture()
    # Prompt hard cap (12M) reached: no IFC continuation nudge.
    a = _agent(_snap_unresolved(), defects=["C_IFC_SCHEMA: bad"],
               cum_prompt_tokens=serve.HC_HARD_PROMPT_TOKENS)
    status = asyncio.run(
        a.gate_ifc_unresolved_final(fx["final_message"], 600))
    assert status == "none"
    assert not a.messages and a._ifc_selfstop_nudges == 0
    assert any(
        "hard_cap_active=1" in x and "outcome=skip_hard_cap" in x
        for x in a.logs), a.logs
    st = a.state["hardchecks.json"]
    assert st["ifc_selfstop_hard_cap_active"] is True, st
    assert st["ifc_selfstop"]["hard_cap_active"] is True, st["ifc_selfstop"]
    assert st["ifc_selfstop"]["outcome"] == "skip_hard_cap", st["ifc_selfstop"]

    # Hard-cap convergence trigger set: no nudge.
    b = _agent(_snap_unresolved(), defects=["C_IFC_SCHEMA: bad"],
               trigger="prompt")
    assert asyncio.run(
        b.gate_ifc_unresolved_final(fx["final_message"], 600)) == "none"
    assert not b.messages and b._ifc_selfstop_nudges == 0

    # Low time margin: no nudge.
    c = _agent(_snap_unresolved(), defects=["C_IFC_SCHEMA: bad"], left=30)
    assert asyncio.run(
        c.gate_ifc_unresolved_final(fx["final_message"], 30)) == "none"
    assert not c.messages and c._ifc_selfstop_nudges == 0
    assert any("outcome=skip_low_time" in x for x in c.logs), c.logs

    # Exhausted continuation-nudge budget: explicit stop, never a new nudge.
    d = _agent(_snap_unresolved(), defects=["C_IFC_SCHEMA: bad"])
    d._ifc_selfstop_nudges = serve.IFC_SELFSTOP_NUDGES
    d._ifc_selfstop_digest = "f" * 64
    assert asyncio.run(
        d.gate_ifc_unresolved_final(fx["final_message"], 600)) == "stop"
    assert not d.messages and d._ifc_selfstop_nudges == serve.IFC_SELFSTOP_NUDGES
    assert any("ifc self-stop stop: nudge budget exhausted" in x
               for x in d.logs), d.logs


def test_clean_ifc_and_ordinary_task_no_false_positive():
    # Clean IFC snapshot + real conclusion final: no nudge, no probe log.
    a = _agent(_snap_clean(), defects=[])
    status = asyncio.run(a.gate_ifc_unresolved_final(
        "Delivered submission/model.ifc; all checks passed.", 600))
    assert status == "none"
    assert not a.messages and not a.logs
    assert a._ifc_selfstop_nudges == 0

    # Stale hc_last C_IFC_SCHEMA from before the model fixed the file: the
    # fresh analyze snapshot is clean, so no nudge (no false positive).
    b = _agent(_snap_clean(), defects=["C_IFC_SCHEMA: stale before last edit"])
    status_b = asyncio.run(b.gate_ifc_unresolved_final(
        "Delivered submission/model.ifc; all checks passed.", 600))
    assert status_b == "none"
    assert not b.messages and not b.logs
    assert b._ifc_selfstop_nudges == 0

    # Ordinary non-IFC task (docx/report): never hits the IFC gate.
    c = _agent(
        {"files": {"report.docx": {"ext": ".docx", "chars": 1234}}},
        defects=["C_MISSING_JSON_KEY: report foundations missing"])
    c.deliverables = ["output/report.docx"]
    status_c = asyncio.run(c.gate_ifc_unresolved_final(
        "Delivered output/report.docx; all checks passed.", 600))
    assert status_c == "none"
    assert not c.messages and not c.logs
    assert c._ifc_selfstop_nudges == 0
    # The generic P1-31 detector still handles plan-only sentences for
    # non-IFC tasks; that is unchanged.
    assert asyncio.run(
        c.nudge_incomplete_final("Let me investigate and fix.", 600)) is True
    assert len(c.messages) == 1

    # Source call-site: IFC gate runs before the generic incomplete-final
    # nudge, and stop/nudge statuses are handled in the final branch.
    src = open(os.path.join(ROOT, "serve.py"), encoding="utf-8").read()
    seg = src[src.index("ifc_gate = await self.gate_ifc_unresolved_final"):]
    assert seg.index("gate_ifc_unresolved_final") < seg.index(
        "if await self.nudge_incomplete_final(text, left):")
    assert 'if ifc_gate == "stop":' in seg[:700]
    assert 'if ifc_gate == "nudge":' in seg[:400]


def main():
    test_fixture_and_datacenter_final_detector()
    test_ifc_unresolved_final_nudges_and_records_probe_state()
    test_ifc_selfstop_digest_unchanged_logs_and_stops()
    test_ifc_selfstop_digest_change_then_bounded_budget_exhausted()
    test_ifc_selfstop_resolved_after_nudge_records_digest_changed()
    test_unresolved_ifc_normal_looking_final_still_nudged()
    test_finish_cap_path_uses_ifc_unresolved_gate()
    test_hard_cap_low_time_budget_exhausted_do_not_nudge()
    test_clean_ifc_and_ordinary_task_no_false_positive()
    print("ok")


if __name__ == "__main__":
    main()