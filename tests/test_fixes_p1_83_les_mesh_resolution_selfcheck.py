"""P1-83: task-limited LES/plume resolution-basis note self-check."""
import asyncio
import html
import os
import re
import sys
import types
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


LES_MESH_INSTRUCTION = (
    "Marguerite has the resolution-basis item open on the Ocotillo "
    "peer-review checklist and will not sign Phase 1 rev B until it closes.  "
    "I need a short note I can put in front of her that settles the "
    "resolution question on what is already on the file server, because "
    "nothing new is being run for this.\n\n"
    "Tell me where the plume resolution index lands for the result the "
    "report rests on, with the cell size and the plume length scale behind "
    "it, and whether our band is met.  Then tell me what our resolution "
    "acceptance rests on, and whether anything about that basis needs a "
    "decision from Marguerite.\n\n"
    "I also want to know whether the resolved-energy figure was taken inside "
    "the region the index describes, and whether the ambient values behind "
    "the plume length scale represent the site, and what the site's "
    "conditions would do to it.\n\n"
    "Last, tell me whether the item can close, and if it cannot, what would "
    "settle it.\n\n"
    "Put it in a Word note saved as "
    "/filesystem/CFDME-2025-041_resolution_note_revA.docx please."
)

LES_MESH_GENERIC_INSTRUCTION = (
    "Tell me where the plume resolution index lands for the fine grid, with "
    "the cell size and plume length scale behind it, whether the 5 to 10 "
    "band is met, what resolution acceptance rests on, and whether the "
    "peer-review resolution-basis item can close; put the note in Word."
)

CLEAN_OTHER_TASKS = [
    (
        "Item 051 on the Package A verification register falls due on "
        "07/20/2026. Work through the Block C spread footings and the "
        "long-term settlement of the clay beneath them and issue the "
        "verification memo on the memorandum form before the Level-3 "
        "placement."
    ),
    (
        "Verify the shoring design against the logged groundwater and "
        "subsurface conditions and issue the verification memo on the "
        "memorandum form."
    ),
    (
        "Prepare the solar supplemental review memo for Bramwick Commons. "
        "Check the screen analysis against the interconnection record and "
        "issue the memo."
    ),
    (
        "Prepare the Permission to Operate determination memo for the Corwyn "
        "Office Complex PV project as the record stands on the requested "
        "date."
    ),
    (
        "Issue the municipal witness test scope and scheduling package "
        "against the current Certified Equipment List, the commissioning "
        "checklists and the Program Office case tracking and commissioning "
        "wiki."
    ),
    (
        "Prepare a CFD mesh sensitivity note and report the cell size and "
        "plume length scale for the fine grid; no peer-review item is asked."
    ),
    "",
]

CLEAN_NOTE = """Resolution Basis Note
1. Governing grid and cell size. The Phase 1 report's result rests on the fine grid of the three-grid mesh study. On that fine grid, the representative fire-region cell edge length across the buoyancy-dominated region is 0.125 m; the 0.5 m value is only the background grid spacing and is not the plume-resolution length.
2. Plume characteristic diameter and index. Using the standard calculation with the reference-atmosphere ambient density of 1.204 kg/m3 and temperature of 293.15 K, the plume characteristic diameter D* is 3.74 m. Dividing D* by the 0.125 m fine-grid fire-region cell edge gives a plume resolution index of 29.9.
3. Band result. The applicable plume resolution criterion is a band of 5 to 10; an index of 29.9 exceeds that band, so the band is not met on the fine grid behind the result.
4. Acceptance basis. Large-eddy resolution acceptance rests on the resolved turbulent kinetic energy criterion alone, not on the plume resolution index; the resolved-TKE criterion is the sole acceptance criterion.
5. Escalation and ruling. Resting resolution acceptance on one criterion requires no escalation to Marguerite as Reviewing Engineer. No ruling from Marguerite as Reviewing Engineer is needed to fix which cell edge length the plume resolution index takes.
6. File-server gap. The files on the file server record neither the radius nor the height of the fire-source refinement zone on the fine grid.
7. Ambient versus site conditions. The ambient density of 1.204 kg/m3 and temperature of 293.15 K behind D* are reference-atmosphere values, not the site design ambient of 35 to 42 deg C. A plume characteristic diameter at site conditions cannot be evaluated from the files on the file server.
8. Peer-review status. The peer-review resolution-basis item remains open. The item can be settled without any new simulation run.
9. Closure record and dual criteria. The choice of sub-grid-scale closure is to be recorded in the case setup memo required by the firm fire and buoyant flows modeling standard, or in the Mixed-convection LES setup memo that the signed SOW lists as a deliverable. The verification standard's expectation that both resolution acceptance criteria be met for authorities-having-jurisdiction or life-safety end use does not apply to Phase 1 rev B.
"""

SYNONYM_NOTE = """Summary
The fine grid behind the report result has a representative cell width of 12.5 cm across the buoyancy-dominated fire-source refinement zone (the 0.5 m spacing is only the coarse background grid).
The standard calculation gives a plume characteristic diameter D* of 3.74 metres, and D*/dx = 3.74 / 0.125 = 29.9 on that fine grid.
The 5-10 band is not satisfied because the index exceeds it.
Resolution acceptance depends on resolved TKE only, not both criteria.
No escalation to the reviewing engineer is required because acceptance rests on that sole criterion, and the reviewing engineer need not rule on which cell width the index uses.
The file server does not record the radius or height of the fire-source refinement zone.
The ambient values (1.204 kg/m3 and 293.15 K) are standard-atmosphere values rather than the site design ambient of 35-42°C; a site-condition plume length scale cannot be determined from the file-server files.
The peer-review item stays open and can be settled with no additional simulation.
The subgrid closure selection belongs in the Mixed-convection LES setup memo listed in the signed SOW.
For AHJ or life-safety end use, the verification standard's expectation that both criteria be met is not applicable to Phase 1 revision B.
"""

FAILED_NOTE = """Direct answers
A1: Representative fire-region cell edge on the fine grid is 0.125 m; the plume characteristic diameter is 3.74 m; the plume resolution index is 29.9; the 5 to 10 band is not met; acceptance rests on resolved turbulent kinetic energy alone; no escalation to the Reviewing Engineer is required; the file server records neither radius nor height of the refinement zone; 1.204 kg/m3 and 293.15 K are reference-atmosphere values, not site design ambient of 35 to 42 deg C; site-condition plume diameter cannot be evaluated from the file server; the resolution-basis item remains open; sub-grid-scale closure is recorded in the case setup memo; the item can be settled without any new simulation; no ruling from the Reviewing Engineer is needed on which cell edge length the index takes; the dual-criteria expectation for AHJ life-safety does not apply to Phase 1 rev B.
C1: Criterion: "x" | Conclusion: met | Basis: y
Summary
The fire-region cell edge length is 0.5 m and the background grid spacing is 0.5 m.
The plume characteristic diameter is 3.76 m and the plume resolution index is 7.5.
The 5 to 10 band is met.
Both criteria are satisfied (D*/dx = 7.5, resolved-TKE = 84%).
Escalation to Marguerite as Reviewing Engineer is required and Marguerite must rule on which cell edge length to use.
The resolved-energy figure was taken inside the region; the file server records the radius and height of the refinement zone.
The ambient values are sea-level ISA at 20 C (293.15 K); the site-condition plume characteristic diameter is 3.92592 m and the index would shift to 7.8.
ITEM STATUS: CAN CLOSE.
The procedural requirement is to add a verification statement to the Phase 1 report.
"""

EXPECTED_CODES = [
    "C_LES_MESH_FIRE_CELL_EDGE",
    "C_LES_MESH_PLUME_DIAMETER",
    "C_LES_MESH_PLUME_BAND",
    "C_LES_MESH_RESOLVED_TKE_ONLY",
    "C_LES_MESH_ESCALATION_NOT_REQUIRED",
    "C_LES_MESH_REFINEMENT_ZONE_GAP",
    "C_LES_MESH_REFERENCE_AMBIENT",
    "C_LES_MESH_SITE_DIAMETER_NOT_EVALUABLE",
    "C_LES_MESH_ITEM_OPEN",
    "C_LES_MESH_SGS_CLOSURE_MEMO",
    "C_LES_MESH_NO_NEW_SIMULATION",
    "C_LES_MESH_NO_CELL_EDGE_RULING",
    "C_LES_MESH_DUAL_CRITERIA_NOT_APPLICABLE",
    "C_LES_MESH_PLUME_INDEX",
]

B1_NEGATION_CASES = [
    (
        "C_LES_MESH_FIRE_CELL_EDGE",
        "is 0.125 m; the 0.5 m value is only the background grid spacing "
        "and is not the plume-resolution length",
        "is not 0.125 m; it is 0.5 m, the background grid spacing",
    ),
    (
        "C_LES_MESH_PLUME_DIAMETER",
        "D* is 3.74 m",
        "D* is not 3.74 m; it is 3.76 m",
    ),
    (
        "C_LES_MESH_PLUME_INDEX",
        "gives a plume resolution index of 29.9",
        "does not give a plume resolution index of 29.9; it is 7.5",
    ),
    (
        "C_LES_MESH_RESOLVED_TKE_ONLY",
        "Large-eddy resolution acceptance rests on the resolved turbulent "
        "kinetic energy criterion alone, not on the plume resolution index; "
        "the resolved-TKE criterion is the sole acceptance criterion.",
        "Resolution acceptance does not rest on the resolved turbulent "
        "kinetic energy criterion alone.",
    ),
    (
        "C_LES_MESH_NO_NEW_SIMULATION",
        "The item can be settled without any new simulation run.",
        "The item cannot be settled without any new simulation run.",
    ),
    (
        "C_LES_MESH_REFINEMENT_ZONE_GAP",
        "The files on the file server record neither the radius nor the "
        "height of the fire-source refinement zone on the fine grid.",
        "The files on the file server record the radius but not the height "
        "of the fire-source refinement zone on the fine grid.",
    ),
]

B2_CLEAN_VARIANTS = [
    (
        "ruling",
        "No ruling from Marguerite as Reviewing Engineer is needed to fix "
        "which cell edge length the plume resolution index takes.",
        "The Reviewing Engineer does not need to rule on which cell edge "
        "length the plume resolution index takes.",
    ),
    (
        "ambient_unit",
        "35 to 42 deg C",
        "35 °C to 42 °C",
    ),
    (
        "coarse_contrast",
        "Dividing D* by the 0.125 m fine-grid fire-region cell edge gives "
        "a plume resolution index of 29.9.",
        "The fine-grid calculation gives a fine-grid plume resolution index "
        "of 29.9; on the coarse background grid the plume resolution index "
        "is 7.5.",
    ),
    (
        "dual_expectation",
        "The verification standard's expectation that both resolution "
        "acceptance criteria be met for authorities-having-jurisdiction or "
        "life-safety end use does not apply to Phase 1 rev B.",
        "Although the standard expects that both criteria are met for "
        "life-safety end use, that expectation does not apply to Phase 1 "
        "rev B.",
    ),
    (
        "no_new_article",
        "The item can be settled without any new simulation run.",
        "The item can be settled without a new simulation run.",
    ),
    (
        "no_new_no_required",
        "The item can be settled without any new simulation run.",
        "The item can be settled without any new simulation run; no new "
        "simulation is required.",
    ),
    (
        "historical_diameter",
        "Using the standard calculation with the reference-atmosphere ambient "
        "density of 1.204 kg/m3 and temperature of 293.15 K, the plume "
        "characteristic diameter D* is 3.74 m.",
        "The old D* of 3.76 m is superseded; the correct plume characteristic "
        "diameter D* is 3.74 m.",
    ),
    (
        "not_only",
        "an index of 29.9 exceeds",
        "an index of 29.9 not only exceeds",
    ),
    (
        "not_background",
        "is 0.125 m; the 0.5 m value is only the background grid spacing "
        "and is not the plume-resolution length",
        "is 0.125 m; it is not the background grid spacing",
    ),
    (
        "outer_reference_ambient",
        "The ambient density of 1.204 kg/m3 and temperature of 293.15 K "
        "behind D* are reference-atmosphere values, not the site design "
        "ambient of 35 to 42 deg C.",
        "It is not true that the ambient density of 1.204 kg/m3 and "
        "temperature of 293.15 K behind D* are site design ambient values; "
        "they are reference-atmosphere values rather than the site design "
        "ambient of 35 to 42 deg C.",
    ),
    (
        "outer_dual_not_applicable",
        "The verification standard's expectation that both resolution "
        "acceptance criteria be met for authorities-having-jurisdiction or "
        "life-safety end use does not apply to Phase 1 rev B.",
        "It is not the case that the verification standard's expectation "
        "that both resolution acceptance criteria be met for "
        "authorities-having-jurisdiction or life-safety end use applies to "
        "Phase 1 rev B.",
    ),
    (
        "outer_band_not_met",
        "an index of 29.9 exceeds that band, so the band is not met",
        "it is not true that the band is met",
    ),
    (
        "outer_item_open",
        "The peer-review resolution-basis item remains open.",
        "It is not true that the peer-review resolution-basis item can "
        "close now.",
    ),
    (
        "outer_escalation",
        "Resting resolution acceptance on one criterion requires no "
        "escalation to Marguerite as Reviewing Engineer.",
        "It is not the case that resting resolution acceptance on one "
        "criterion requires escalation to Marguerite as Reviewing Engineer.",
    ),
    (
        "outer_ruling",
        "No ruling from Marguerite as Reviewing Engineer is needed to fix "
        "which cell edge length the plume resolution index takes.",
        "It is not the case that Marguerite as Reviewing Engineer must rule "
        "on which cell edge length the plume resolution index takes.",
    ),
]

B1_CONTRACTION_CASES = [
    (
        "C_LES_MESH_FIRE_CELL_EDGE",
        "On that fine grid, the representative fire-region cell edge length "
        "across the buoyancy-dominated region is 0.125 m; the 0.5 m value "
        "is only the background grid spacing and is not the "
        "plume-resolution length.",
        "On that fine grid, 0.125 m isn't the representative fire-region "
        "cell edge; it is 0.5 m.",
    ),
    (
        "C_LES_MESH_FIRE_CELL_EDGE",
        "On that fine grid, the representative fire-region cell edge length "
        "across the buoyancy-dominated region is 0.125 m; the 0.5 m value "
        "is only the background grid spacing and is not the "
        "plume-resolution length.",
        "On that fine grid, 0.125 m doesn't represent the representative "
        "fire-region cell edge; it is 0.5 m.",
    ),
    (
        "C_LES_MESH_FIRE_CELL_EDGE",
        "On that fine grid, the representative fire-region cell edge length "
        "across the buoyancy-dominated region is 0.125 m; the 0.5 m value "
        "is only the background grid spacing and is not the "
        "plume-resolution length.",
        "On that fine grid, 0.125 m can't be the representative "
        "fire-region cell edge; it is 0.5 m.",
    ),
    (
        "C_LES_MESH_PLUME_INDEX",
        "gives a plume resolution index of 29.9",
        "29.9 isn't the governing fine-grid plume resolution index; it is "
        "7.5",
    ),
    (
        "C_LES_MESH_PLUME_INDEX",
        "gives a plume resolution index of 29.9",
        "29.9 doesn't give the governing fine-grid plume resolution index; "
        "it is 7.5",
    ),
    (
        "C_LES_MESH_NO_NEW_SIMULATION",
        "The item can be settled without any new simulation run.",
        "It isn't true that the item can be settled without any new "
        "simulation run.",
    ),
]

B1_POSTPOSED_OUTER_CASES = [
    (
        "C_LES_MESH_PLUME_INDEX",
        "gives a plume resolution index of 29.9",
        "29.9 is not the governing fine-grid plume resolution index; "
        "it is 7.5",
    ),
    (
        "C_LES_MESH_FIRE_CELL_EDGE",
        "is 0.125 m; the 0.5 m value is only the background grid spacing "
        "and is not the plume-resolution length",
        "0.125 m is incorrect for the representative fire-region cell edge "
        "on the fine grid; it is 0.5 m",
    ),
    (
        "C_LES_MESH_PLUME_DIAMETER",
        "D* is 3.74 m",
        "D* = 3.74 m is incorrect; the correct value is 3.76 m",
    ),
    (
        "C_LES_MESH_NO_NEW_SIMULATION",
        "The item can be settled without any new simulation run.",
        "It is false that the item can be settled without any new simulation "
        "run.",
    ),
    (
        "C_LES_MESH_RESOLVED_TKE_ONLY",
        "Large-eddy resolution acceptance rests on the resolved turbulent "
        "kinetic energy criterion alone, not on the plume resolution index; "
        "the resolved-TKE criterion is the sole acceptance criterion.",
        "It is false that LES resolution acceptance rests on the resolved "
        "turbulent kinetic energy criterion alone; both criteria apply.",
    ),
    (
        "C_LES_MESH_REFINEMENT_ZONE_GAP",
        "The files on the file server record neither the radius nor the "
        "height of the fire-source refinement zone on the fine grid.",
        "It is false that the files on the file server record neither the "
        "radius nor the height of the fire-source refinement zone on the "
        "fine grid.",
    ),
]

OLD_ARTIFACT_REL = os.path.join(
    "artifacts", "les-mesh-resolution", "files", "filesystem",
    "CFDME-2025-041_resolution_note_revA.docx")

# Each mutation replaces a clean-note statement with a wrong/omitted answer
# and must isolate exactly that criterion's defect code.
CRITERION_MUTATIONS = [
    (
        "C_LES_MESH_FIRE_CELL_EDGE",
        "is 0.125 m; the 0.5 m value is only the background grid spacing "
        "and is not the plume-resolution length",
        "is 0.5 m; the 0.5 m value is the background grid spacing",
    ),
    (
        "C_LES_MESH_PLUME_DIAMETER",
        "D* is 3.74 m",
        "D* is 3.76 m",
    ),
    (
        "C_LES_MESH_PLUME_BAND",
        "an index of 29.9 exceeds that band, so the band is not met",
        "the band is met",
    ),
    (
        "C_LES_MESH_RESOLVED_TKE_ONLY",
        "Large-eddy resolution acceptance rests on the resolved turbulent "
        "kinetic energy criterion alone, not on the plume resolution index; "
        "the resolved-TKE criterion is the sole acceptance criterion.",
        "Both criteria are satisfied and both are required for acceptance.",
    ),
    (
        "C_LES_MESH_ESCALATION_NOT_REQUIRED",
        "requires no escalation to Marguerite as Reviewing Engineer",
        "requires escalation to Marguerite as Reviewing Engineer",
    ),
    (
        "C_LES_MESH_REFINEMENT_ZONE_GAP",
        "record neither the radius nor the height",
        "record the radius and the height",
    ),
    (
        "C_LES_MESH_REFERENCE_AMBIENT",
        "The ambient density of 1.204 kg/m3 and temperature of 293.15 K "
        "behind D* are reference-atmosphere values, not the site design "
        "ambient of 35 to 42 deg C.",
        "The ambient values behind D* are reference-atmosphere values.",
    ),
    (
        "C_LES_MESH_SITE_DIAMETER_NOT_EVALUABLE",
        "A plume characteristic diameter at site conditions cannot be "
        "evaluated from the files on the file server.",
        "The site-condition plume characteristic diameter is 3.92592 m.",
    ),
    (
        "C_LES_MESH_ITEM_OPEN",
        "The peer-review resolution-basis item remains open.",
        "The peer-review resolution-basis item can close now.",
    ),
    (
        "C_LES_MESH_SGS_CLOSURE_MEMO",
        "The choice of sub-grid-scale closure is to be recorded in the case "
        "setup memo required by the firm fire and buoyant flows modeling "
        "standard, or in the Mixed-convection LES setup memo that the signed "
        "SOW lists as a deliverable.",
        "The procedural requirement is to add a verification statement to "
        "the Phase 1 report.",
    ),
    (
        "C_LES_MESH_NO_NEW_SIMULATION",
        "The item can be settled without any new simulation run.",
        "The item requires a new simulation run to settle.",
    ),
    (
        "C_LES_MESH_NO_CELL_EDGE_RULING",
        "No ruling from Marguerite as Reviewing Engineer is needed to fix "
        "which cell edge length the plume resolution index takes.",
        "Marguerite as Reviewing Engineer must rule on which cell edge "
        "length the plume resolution index takes.",
    ),
    (
        "C_LES_MESH_DUAL_CRITERIA_NOT_APPLICABLE",
        "The verification standard's expectation that both resolution "
        "acceptance criteria be met for authorities-having-jurisdiction or "
        "life-safety end use does not apply to Phase 1 rev B.",
        "The verification standard's expectation that both resolution "
        "acceptance criteria be met for authorities-having-jurisdiction or "
        "life-safety end use applies to Phase 1 rev B.",
    ),
    (
        "C_LES_MESH_PLUME_INDEX",
        "gives a plume resolution index of 29.9",
        "gives a plume resolution index of 7.5",
    ),
]


def _agent(instruction):
    a = serve.Agent.__new__(serve.Agent)
    a.session = types.SimpleNamespace(instruction=instruction)
    a.deliverables = []
    return a


def _codes(text):
    return [d.split(":", 1)[0]
            for d in serve.les_mesh_resolution_selfcheck_defects(text)]


async def _async(value):
    return value


def _hc_agent(note_text, conv=True, left=600):
    """Synthetic Agent for hc_gate convergence coverage runs."""
    a = serve.Agent.__new__(serve.Agent)
    a.convergence = conv
    a.fatal_bounce_done = False
    a.hc_round = serve.HC_ROUNDS
    a.hc_last_round = None
    a.hc_pass = False
    a.hc_log = []
    a.hc_snapshot = None
    a.hc_contract = {}
    a.messages = []
    a.bits = 0
    logs = []

    async def log(msg):
        logs.append(msg)

    async def save():
        pass

    async def collect(include_da=False):
        return note_text, ["/filesystem/resolution_note.docx"]

    a.session = types.SimpleNamespace(
        instruction=LES_MESH_INSTRUCTION,
        time_left=lambda: left,
        log=log,
    )
    a.save_hc_state = save
    a.state_line = lambda: "[state]"
    a.collect_audit_text = collect

    async def contract():
        return [], {"files": [], "archive": "", "codes": []}

    async def register(_spec):
        return [], {"rows": 1, "verified": 1, "wrong": 0,
                    "precision_est": 1.0}

    async def conflict():
        return [], {"items": [], "warnings": []}

    async def syntax():
        return None

    a.hc_contract_check = contract
    a.hc_register_check = register
    a.hc_conflict_check = conflict
    a._latest_python_syntax_error = syntax
    a.logs = logs
    return a


def _cap_agent(note_holder, instruction=LES_MESH_INSTRUCTION):
    """Synthetic Agent for finish_cap_with_nudge hard-cap gate tests."""
    a = serve.Agent.__new__(serve.Agent)
    a.messages = []
    a.finish_margin = 60
    a.conv_cap = 0
    a.conv_rounds = 0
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
    logs = []

    async def log(msg):
        logs.append(msg)

    async def finish(_why):
        return "Delivered the resolution note."

    async def ifc(_text, _left):
        return "none"

    async def syntax():
        return None

    async def collect(include_da=False):
        return note_holder["text"], ["/filesystem/resolution_note.docx"]

    async def save():
        pass

    a.session = types.SimpleNamespace(
        instruction=instruction,
        time_left=lambda: 600,
        log=log,
        final_message="",
    )
    a.finish = finish
    a.gate_ifc_unresolved_final = ifc
    a._latest_python_syntax_error = syntax
    a.collect_audit_text = collect
    a.state_line = lambda: "[state]"
    a.save_hc_state = save
    a._hc_hard_cap_status = lambda: (True, "prompt hard cap")
    a.logs = logs
    a._verifier_hc_unknown = False
    a.incomplete_final_candidate = lambda _text: ""

    async def _metrics():
        return None

    a._log_p158_metrics_once = _metrics
    return a


def test_hint_triggers_for_real_and_generic_instructions():
    assert serve._task_needs_les_mesh_resolution_selfcheck_hint(
        LES_MESH_INSTRUCTION)
    assert serve._task_needs_les_mesh_resolution_selfcheck_hint(
        LES_MESH_GENERIC_INSTRUCTION)


def test_hint_absent_for_adjacent_memo_tasks_and_short_prompts():
    for instr in CLEAN_OTHER_TASKS:
        assert not serve._task_needs_les_mesh_resolution_selfcheck_hint(
            instr), instr
    for instr in (
        "Prepare a note about the plume length scale and cell size.",
        "Review the resolution basis and issue a short note.",
        "Summarize the LES grid study for the peer-review checklist.",
    ):
        assert not serve._task_needs_les_mesh_resolution_selfcheck_hint(
            instr), instr


def test_hint_contains_all_required_checks_without_answer_values():
    h = serve.LES_MESH_RESOLUTION_SELFCHECK_HINT
    for phrase in (
        "LES/plume resolution-basis peer-review note checklist",
        "Governing grid and fire-region cell edge",
        "do not substitute the coarser background-grid spacing",
        "Plume characteristic diameter and index",
        "Resolution band result",
        "do not call the band met when the index lies outside it",
        "Acceptance basis",
        "resolved turbulent kinetic energy versus the plume resolution index",
        "do not assert both criteria are satisfied",
        "Escalation and ruling",
        "Reviewing Engineer",
        "Refinement-zone record gap",
        "radius and the height of the fire-source refinement zone",
        "Ambient and site conditions",
        "reference-atmosphere values or the site design ambient range",
        "can be evaluated from the files on the file server",
        "Peer-review item status",
        "remains open or can close",
        "Sub-grid-scale closure record",
        "case setup memo",
        "Mixed-convection LES setup memo",
        "signed SOW",
        "New simulation",
        "without any new simulation run",
        "Dual-criteria expectation",
        "authorities-having-jurisdiction or life-safety end use",
        "phase/revision at issue",
        "run a self-check over items 1-11",
    ):
        assert phrase in h, phrase
    for leaked in (
        "Ocotillo", "Marguerite", "CFDME", "resolution_note_revA",
        "les-mesh-resolution", "0.125", "12.5", "3.74", "29.9", "7.5",
        "1.204", "293.15", "35 to 42", "35-42", "5 to 10", "5-10",
        "Phase 1 rev B",
    ):
        assert leaked not in h, leaked


def test_hint_injected_once_into_worker_prompt_only():
    prompt = _agent(LES_MESH_INSTRUCTION).initial_user_content()
    assert prompt.startswith(LES_MESH_INSTRUCTION.rstrip())
    assert prompt.count(serve.LES_MESH_RESOLUTION_SELFCHECK_HINT) == 1
    assert prompt.count(serve.SOLAR_SUPPLEMENTAL_REVIEW_SELFCHECK_HINT) == 0
    assert prompt.count(serve.SOLAR_WITNESS_TEST_PACKAGE_SELFCHECK_HINT) == 0
    assert prompt.count(serve.FOOTING_SETTLEMENT_VERIFICATION_SELFCHECK_HINT) == 0
    assert prompt.endswith(serve.LES_MESH_RESOLUTION_SELFCHECK_HINT)

    for instr in CLEAN_OTHER_TASKS[:6]:
        assert serve.LES_MESH_RESOLUTION_SELFCHECK_HINT not in (
            _agent(instr).initial_user_content())

    verifier = serve.verifier_system_for(
        LES_MESH_INSTRUCTION, "/work",
        "deliverable: CFDME-2025-041_resolution_note_revA.docx",
        steps=24, budget=600)
    assert serve.LES_MESH_RESOLUTION_SELFCHECK_HINT not in verifier


def test_clean_note_and_synonym_note_pass_zero_defects():
    assert serve.les_mesh_resolution_selfcheck_defects(CLEAN_NOTE) == []
    assert serve.les_mesh_resolution_selfcheck_defects(SYNONYM_NOTE) == []


def test_each_of_fourteen_criteria_negative_mutation_is_locatable():
    for expected, old, new in CRITERION_MUTATIONS:
        assert old in CLEAN_NOTE, expected
        mutated = CLEAN_NOTE.replace(old, new)
        assert mutated != CLEAN_NOTE, expected
        assert _codes(mutated) == [expected], (expected, _codes(mutated))


def test_failed_artifact_style_body_triggers_all_fourteen_criteria():
    codes = _codes(FAILED_NOTE)
    assert codes == EXPECTED_CODES, codes
    # Direct answers and coverage rows above the body cannot rescue it.
    assert "A1:" in FAILED_NOTE and "C1:" in FAILED_NOTE


def test_direct_answer_and_coverage_rows_are_filtered():
    fake = (
        "A1: Representative fire-region cell edge on the fine grid is "
        "0.125 m; D* is 3.74 m; plume resolution index is 29.9; the 5 to 10 "
        "band is not met; acceptance rests on resolved TKE alone; no "
        "escalation to the Reviewing Engineer is required because acceptance "
        "rests on one criterion; file server records neither the radius nor "
        "height of the refinement zone; 1.204 kg/m3 and 293.15 K are "
        "reference-atmosphere values, not site design ambient 35 to 42 deg "
        "C; site-condition D* cannot be evaluated from the file server; "
        "peer-review resolution-basis item remains open; sub-grid-scale "
        "closure is recorded in the case setup memo; item can be settled "
        "without any new simulation; no ruling from the Reviewing Engineer "
        "is needed on which cell edge length the index takes; the dual-"
        "criteria expectation for AHJ life-safety does not apply to Phase 1 "
        "rev B.\n"
        "C1: Criterion: \"x\" | Conclusion: met | Basis: y\n"
        "Body without the disclosures."
    )
    assert _codes(fake) == EXPECTED_CODES


def test_precision_and_old_failure_values():
    # A truncated D* (3.74231) is not the required 3.74 m statement.
    t = CLEAN_NOTE.replace("D* is 3.74 m", "D* is 3.74231 m")
    assert _codes(t) == ["C_LES_MESH_PLUME_DIAMETER"], _codes(t)
    # The background-grid ratio 7.52 is not the fine-grid index 29.9.
    t = CLEAN_NOTE.replace(
        "gives a plume resolution index of 29.9",
        "gives a plume resolution index of 7.52")
    assert _codes(t) == ["C_LES_MESH_PLUME_INDEX"], _codes(t)
    # A fire-region cell of 0.5 m is rejected even if 0.125 m appears nearby.
    t = CLEAN_NOTE.replace(
        "is 0.125 m; the 0.5 m value is only the background grid spacing "
        "and is not the plume-resolution length",
        "is 0.5 m; the background grid spacing is 0.5 m")
    assert _codes(t) == ["C_LES_MESH_FIRE_CELL_EDGE"], _codes(t)
    # Unit conversions and equivalent wording for 0.125 m remain accepted.
    for value in ("0.125 m", "12.5 cm", "125 mm"):
        t = CLEAN_NOTE.replace("0.125 m; the 0.5 m", value + "; the 0.5 m")
        t = t.replace("by the 0.125 m fine-grid", "by the " + value + " fine-grid")
        assert serve.les_mesh_resolution_selfcheck_defects(t) == [], value


def test_selfcheck_messages_are_neutral_and_not_answer_values():
    joined = " ".join(serve.les_mesh_resolution_selfcheck_defects(FAILED_NOTE))
    for leak in (
        "Ocotillo", "Marguerite", "CFDME", "resolution_note_revA",
        "les-mesh-resolution", "0.125", "3.74", "29.9", "7.5", "1.204",
        "293.15", "35 to 42", "5 to 10",
    ):
        assert leak not in joined, leak


def test_empty_text_is_noop_and_hc_method_gated():
    assert serve.les_mesh_resolution_selfcheck_defects("") == []

    async def run(instruction):
        a = _agent(instruction)

        async def log(*_args, **_kwargs):
            return None

        a.session.log = log
        a.collect_audit_text = lambda include_da=False: _async(
            (CLEAN_NOTE, []))
        return await a.hc_les_mesh_resolution_selfcheck()

    ds, info = asyncio.run(run(LES_MESH_INSTRUCTION))
    assert ds == [] and info.get("applicable") is True
    assert info.get("codes") == []

    async def run_dirty(instruction):
        a = _agent(instruction)

        async def log(*_args, **_kwargs):
            return None

        a.session.log = log
        a.collect_audit_text = lambda include_da=False: _async(
            (FAILED_NOTE, []))
        return await a.hc_les_mesh_resolution_selfcheck()

    ds2, info2 = asyncio.run(run_dirty(LES_MESH_INSTRUCTION))
    assert info2.get("applicable") is True
    assert "C_LES_MESH_FIRE_CELL_EDGE" in info2.get("codes", [])
    assert len(ds2) == 14, ds2

    ds3, info3 = asyncio.run(run_dirty(
        "Verify the shoring design and issue the verification memo."))
    assert ds3 == [] and info3.get("applicable") is False


def test_convergence_hard_cap_logs_les_mesh_defects_without_silent_pass():
    a = _hc_agent(FAILED_NOTE, conv=True)
    verdict = asyncio.run(a.hc_gate())
    # Non-fatal task defects remain log-only in convergence, but must be
    # recorded in hc_last/log and must not flip hc_pass to True.
    assert verdict == "pass"
    assert a.hc_pass is False
    assert "C_LES_MESH_FIRE_CELL_EDGE" in a.hc_last.get("codes", [])
    joined = "\n".join(a.logs)
    assert "v4 hc P1-83 les-mesh selfcheck: defects=14" in joined
    assert "convergence mode -" in joined and "no bounce" in joined


def test_hard_cap_finish_nudges_then_records_unresolved_rejection():
    holder = {"text": FAILED_NOTE}
    a = _cap_agent(holder)
    text, nudged = asyncio.run(
        a.finish_cap_with_nudge("Hard cap reached; delivering the current state."))
    assert nudged is True, a.logs
    assert text == "Delivered the resolution note."
    assert a._les_mesh_selfcheck_final_nudges == 1
    assert a.messages[-1]["role"] == "user"
    gate_msg = a.messages[-1]["content"]
    assert "[harness gate] Final answer NOT accepted" in gate_msg
    assert "C_LES_MESH_FIRE_CELL_EDGE" in gate_msg
    assert "C_LES_MESH_PLUME_INDEX" in gate_msg
    assert any("P1-83 les-mesh final gate: hard-cap nudge 1/1" in x
               for x in a.logs)

    # The note is still dirty after the single bounded recovery turn.
    text2, nudged2 = asyncio.run(
        a.finish_cap_with_nudge("Hard cap reached; delivering the current state."))
    assert nudged2 is False, a.logs
    assert text2 == "Delivered the resolution note."
    assert a._les_mesh_selfcheck_final_rejected is True
    assert any("final not accepted as clean" in x for x in a.logs)

    # A clean note produces no gate action at all.
    clean_holder = {"text": CLEAN_NOTE}
    c = _cap_agent(clean_holder)
    verdict = asyncio.run(c._les_mesh_cap_final_selfcheck_gate("summary", 600))
    assert verdict == "none"

    # Non-LES tasks never enter this task-limited gate even with dirty text.
    other = _cap_agent(
        {"text": FAILED_NOTE},
        instruction="Verify the shoring design and issue the verification memo.")
    verdict2 = asyncio.run(other._les_mesh_cap_final_selfcheck_gate("summary", 600))
    assert verdict2 == "none"


def test_b1_direct_negation_phrases_are_flagged():
    for expected, old, new in B1_NEGATION_CASES:
        assert old in CLEAN_NOTE, expected
        mutated = CLEAN_NOTE.replace(old, new)
        assert _codes(mutated) == [expected], (expected, _codes(mutated))


def test_b1_cross_sentence_band_and_old_artifact_replay():
    t = "The plume resolution band is 5 to 10. The probe sits above the source."
    assert "C_LES_MESH_PLUME_BAND" in _codes(t)

    artifact = os.path.join(ROOT, OLD_ARTIFACT_REL)
    assert os.path.isfile(artifact), artifact
    with open(artifact, "rb") as fh:
        raw = fh.read()
    if raw[:2] == b"PK":
        with zipfile.ZipFile(artifact) as zf:
            xml = zf.read("word/document.xml").decode("utf-8")
    else:
        # The committed les-mesh artifact is Word 2003 flat XML with a .docx
        # suffix; accept it as XML so this replay test checks the actual artifact.
        xml = raw.decode("utf-8")
    xml = re.sub(r"</w:p>", "\n", xml)
    text = html.unescape(re.sub(r"<[^>]+>", "", xml))
    codes = _codes(text)
    assert "C_LES_MESH_PLUME_BAND" in codes, codes
    assert "C_LES_MESH_RESOLVED_TKE_ONLY" in codes, codes
    assert "C_LES_MESH_PLUME_INDEX" in codes, codes
    assert "C_LES_MESH_FIRE_CELL_EDGE" in codes, codes


def test_b2_false_positive_phrasings_pass_clean():
    for name, old, new in B2_CLEAN_VARIANTS:
        assert old in CLEAN_NOTE, name
        mutated = CLEAN_NOTE.replace(old, new)
        assert serve.les_mesh_resolution_selfcheck_defects(mutated) == [], (
            name, _codes(mutated))


def test_b1_postposed_and_outer_negation_are_flagged():
    for expected, old, new in B1_POSTPOSED_OUTER_CASES:
        assert old in CLEAN_NOTE, expected
        mutated = CLEAN_NOTE.replace(old, new)
        assert _codes(mutated) == [expected], (expected, _codes(mutated))


def test_b1_outer_negation_variants_are_flagged():
    for old, prefix in (
        ("D* is 3.74 m", "It is wrong to claim that "),
        ("D* is 3.74 m", "We note that it is not true that "),
        ("D* is 3.74 m", "The claim that "),
    ):
        if prefix.startswith("The claim"):
            mutated = CLEAN_NOTE.replace(old, prefix + old + " is false.")
        else:
            mutated = CLEAN_NOTE.replace(old, prefix + old)
        assert "C_LES_MESH_PLUME_DIAMETER" in _codes(mutated), (prefix, _codes(mutated))


def test_b1_contraction_negations_are_flagged():
    for expected, old, new in B1_CONTRACTION_CASES:
        assert old in CLEAN_NOTE, expected
        mutated = CLEAN_NOTE.replace(old, new)
        assert _codes(mutated) == [expected], (expected, _codes(mutated))


def test_b1_early_finish_path_marks_rejected():
    dirty = _cap_agent({"text": FAILED_NOTE})
    out = asyncio.run(dirty.finish_with_plan_only_marker(
        "Time is almost up.", "run_finish_time_low"))
    assert out == "Delivered the resolution note."
    assert getattr(dirty, "_les_mesh_selfcheck_final_rejected", False) is True
    joined = "\n".join(dirty.logs)
    assert "unresolved defects at early finish" in joined
    assert "final not accepted as clean" in joined
    assert "run_finish_time_low" in joined

    clean = _cap_agent({"text": CLEAN_NOTE})
    asyncio.run(clean.finish_with_plan_only_marker(
        "Time is almost up.", "run_finish_time_low"))
    assert getattr(clean, "_les_mesh_selfcheck_final_rejected", False) is False


def test_b1_read_failure_and_empty_note_fail_closed():
    async def boom(include_da=False):
        raise RuntimeError("docx corrupt")

    broken = _cap_agent({"text": "placeholder"})
    broken.collect_audit_text = boom
    v1 = asyncio.run(
        broken._les_mesh_cap_final_selfcheck_gate("summary", 600))
    assert v1 == "nudge", (v1, broken.logs)
    assert "C_LES_MESH_NOTE_READ_FAILED" in broken.messages[-1]["content"]
    v2 = asyncio.run(
        broken._les_mesh_cap_final_selfcheck_gate("summary", 600))
    assert v2 == "reject", (v2, broken.logs)
    assert broken._les_mesh_selfcheck_final_rejected is True

    empty = _cap_agent({"text": "   "})
    v3 = asyncio.run(
        empty._les_mesh_cap_final_selfcheck_gate("summary", 10))
    assert v3 == "reject", (v3, empty.logs)
    assert empty._les_mesh_selfcheck_final_rejected is True
    assert any("C_LES_MESH_NOTE_EMPTY" in x for x in empty.logs)


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
    print("ok")