"""P1-55: proactive budget checkpoints with exact residual defects and
ordered repair steps before the hard cap / final gate."""
import asyncio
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


def _agent():
    a = serve.Agent.__new__(serve.Agent)
    a.messages = []
    a.tool_rounds = 0
    a.cum_prompt_tokens = 0
    a.cum_completion_tokens = 0
    a.conv_hard_trigger = ""
    a.conv_trigger = ""
    a.conv_cap = 30
    a.conv_rounds = 0
    a.hc_last = {"round": 1, "defects": [], "codes": []}
    a.hc_log = []
    a.hc_round = 1
    a.hc_pass = False
    a.bits = 0
    a.deliverables = []
    a.hc_snapshot = None
    a._budget_checkpoint_stage = 0
    a._budget_checkpoint_probe = {}
    a._da_cache = {}
    a.ledger = None
    a.finish_margin = 60
    a._ifc_selfstop_hard_cap = lambda: (False, "")
    logs, state = [], {}

    async def log(msg):
        logs.append(msg)

    async def write_state(name, text):
        state[name] = json.loads(text)

    a.session = types.SimpleNamespace(
        instruction="Route MEP...", time_left=lambda: 600,
        log=log, final_message="embed document text")
    a.write_state = write_state
    a.save_hc_state = lambda: _save(a, write_state)
    a.state_line = lambda: "[state] bits=none"
    a.logs = logs
    a.state = state
    return a


async def _save(a, write_state):
    await write_state(serve.HC_STATE_FILE, json.dumps({
        "budget_checkpoint_stage": getattr(a, "_budget_checkpoint_stage", 0),
        "budget_checkpoint_probe": getattr(a, "_budget_checkpoint_probe", {}),
    }))


def test_step_checkpoint_exact_residuals_priority_and_once_only():
    a = _agent()
    a.tool_rounds = 80
    a.hc_last["defects"] = [
        "C_IFC_SCHEMA: `model.ifc` schema violation #12",
        "C_MEP_CONNECTIVITY: busway components=2 (IFC_L88, IFC_L91)",
        "C_PY_SYNTAX: `output/solution.py` line 119 IndentationError",
        "C_MEP_CLASH: tray #5@IFC_L45 overlaps column #9@IFC_L60 >2mm",
    ]
    assert asyncio.run(a.maybe_budget_checkpoint()) is True
    assert len(a.messages) == 1
    msg = a.messages[0]["content"]
    assert "BUDGET CHECKPOINT #1" in msg, msg
    assert "REPAIR ORDER:" in msg and "py_compile" in msg, msg
    # Syntax must be listed first, MEP clash before connectivity before IFC.
    i_syn = msg.index("C_PY_SYNTAX")
    i_clash = msg.index("C_MEP_CLASH")
    i_conn = msg.index("C_MEP_CONNECTIVITY")
    i_ifc = msg.index("C_IFC_SCHEMA")
    assert i_syn < i_clash < i_conn < i_ifc, (i_syn, i_clash, i_conn, i_ifc)
    assert "IFC_L45" in msg and "line 119" in msg, msg
    assert "tool_rounds=80" in msg, msg
    assert a.hc_log[-1]["event"] == "budget_checkpoint", a.hc_log
    assert a.state[serve.HC_STATE_FILE]["budget_checkpoint_stage"] == 1
    assert any("budget checkpoint #1" in x for x in a.logs), a.logs
    # Same stage is not injected twice.
    a.tool_rounds = 100
    assert asyncio.run(a.maybe_budget_checkpoint()) is False
    assert len(a.messages) == 1
    # Stage 2 at 160 tool rounds injects exactly once more.
    a.tool_rounds = 160
    assert asyncio.run(a.maybe_budget_checkpoint()) is True
    assert len(a.messages) == 2
    assert "BUDGET CHECKPOINT #2" in a.messages[1]["content"]
    assert asyncio.run(a.maybe_budget_checkpoint()) is False
    assert len(a.messages) == 2


def test_token_fraction_threshold_triggers_stage():
    _keys = ("HC_HARD_PROMPT_TOKENS", "HC_CHECKPOINT_STAGE1_FRAC",
             "HC_CHECKPOINT_STAGE2_FRAC")
    _old = {k: getattr(serve, k) for k in _keys}
    try:
        serve.HC_HARD_PROMPT_TOKENS = 1_000_000
        serve.HC_CHECKPOINT_STAGE1_FRAC = 0.35
        serve.HC_CHECKPOINT_STAGE2_FRAC = 0.65
        a = _agent()
        a.tool_rounds = 0
        a.cum_prompt_tokens = 349_999
        assert a._budget_checkpoint_stage_now() == 0
        a.cum_prompt_tokens = 350_000
        assert a._budget_checkpoint_stage_now() == 1
        assert asyncio.run(a.maybe_budget_checkpoint()) is True
        assert "prompt_tokens=350000/1000000" in a.messages[0]["content"]
        a.cum_prompt_tokens = 650_000
        assert a._budget_checkpoint_stage_now() == 2
        assert asyncio.run(a.maybe_budget_checkpoint()) is True
        assert "BUDGET CHECKPOINT #2" in a.messages[1]["content"]
        assert a.state[serve.HC_STATE_FILE]["budget_checkpoint_stage"] == 2
    finally:
        for k, v in _old.items():
            setattr(serve, k, v)


def test_hard_cap_blocks_checkpoint_injection():
    a = _agent()
    a.tool_rounds = 200
    a.conv_hard_trigger = "cost"
    a._ifc_selfstop_hard_cap = lambda: (True, "hard cap trigger cost")
    assert asyncio.run(a.maybe_budget_checkpoint()) is False
    assert a.messages == []
    assert a._budget_checkpoint_stage == 0


def test_no_residual_still_emits_refresh_checkpoint():
    a = _agent()
    a.tool_rounds = 80
    assert asyncio.run(a.maybe_budget_checkpoint()) is True
    msg = a.messages[0]["content"]
    assert "no recorded defects yet" in msg and "hc_ifc_run" in msg, msg
    assert "BUDGET CHECKPOINT #1" in msg


def test_priority_ordering_helper():
    ds = [
        "C_IFC_SCHEMA: schema",
        "C_MEP_COVERAGE: row gap",
        "C_MEP_CONNECTIVITY: split",
        "C_MEP_CLASH: overlap",
        "C_PY_SYNTAX: line 3",
        "C_SOLUTION_CRASH: rc=1",
    ]
    ordered = sorted(ds, key=serve.Agent._budget_checkpoint_priority)
    assert [d.split(":")[0] for d in ordered] == [
        "C_PY_SYNTAX", "C_MEP_CLASH", "C_MEP_CONNECTIVITY",
        "C_MEP_COVERAGE", "C_SOLUTION_CRASH", "C_IFC_SCHEMA"]


if __name__ == "__main__":
    for _n, _f in sorted(list(globals().items())):
        if _n.startswith("test_") and callable(_f):
            _f()
    print("P1-55 standalone tests OK")
