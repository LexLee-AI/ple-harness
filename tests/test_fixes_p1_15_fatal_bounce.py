"""P1-15: convergence mode gives one repair bounce for zero-score fatal defects."""
import asyncio
import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402


def _agent(defects, conv=True, left=600, hc_round=None):
    a = serve.Agent.__new__(serve.Agent)
    a.convergence = conv
    a.fatal_bounce_done = False
    a.hc_round = serve.HC_ROUNDS if hc_round is None else hc_round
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

    a.session = types.SimpleNamespace(time_left=lambda: left, log=log)
    a.save_hc_state = save
    a.state_line = lambda: "[state]"

    async def contract():
        return list(defects), {"files": [], "archive": "", "codes": []}

    async def register(_spec):
        return [], {"rows": 1, "verified": 1, "wrong": 0, "precision_est": 1.0}

    async def conflict():
        return [], {"items": [], "warnings": []}

    a.hc_contract_check = contract
    a.hc_register_check = register
    a.hc_conflict_check = conflict
    a.logs = logs
    return a


def main():
    bad = ["C_IFC_BAD: `model.ifc` 缺 ISO-10303-21 头（实际首行 ISO-10302-21;）"]
    a = _agent(bad)
    assert asyncio.run(a.hc_gate()) == "bounce", a.logs
    assert a.fatal_bounce_done is True
    assert a.messages and "C_IFC_BAD" in a.messages[0]["content"]
    assert "ISO-10302-21" in a.messages[0]["content"]
    assert a.logs and "convergence fatal bounce (once)" in a.logs[-1]
    # second fatal defect in the same convergence never bounces again
    n_msg = len(a.messages)
    assert asyncio.run(a.hc_gate()) == "pass", a.logs
    assert len(a.messages) == n_msg
    assert any("convergence mode -" in s and "no bounce" in s for s in a.logs)

    # hc_round below HC_ROUNDS still allows the one bounce
    b = _agent(["C_MISSING_COLUMN: `constraint_register.xlsx`/Register 缺列 document,clause"], hc_round=0)
    assert asyncio.run(b.hc_gate()) == "bounce"
    assert b.hc_round == 1 and b.fatal_bounce_done

    # non-fatal defects stay log-only under convergence
    c = _agent(["T_SIGN: 符号方向可疑"])
    assert asyncio.run(c.hc_gate()) == "pass"
    assert c.fatal_bounce_done is False and not c.messages

    # insufficient time: no bounce
    d = _agent(bad, left=serve.FATAL_BOUNCE_MIN_SECONDS - 1)
    assert asyncio.run(d.hc_gate()) in ("pass", "skip")
    assert d.fatal_bounce_done is False and not d.messages

    # force=True (wrap_up_gates) logs only: never bounces, consumes no flag
    f = _agent(bad)
    assert asyncio.run(f.hc_gate(force=True)) == "pass"
    assert f.fatal_bounce_done is False and not f.messages
    assert any("convergence mode -" in s and "no bounce" in s for s in f.logs)

    # every fatal code (including IFC deep-check codes C_IFC_SCHEMA/GEOM/NO_BODY) is recognized
    for required in ("C_IFC_BAD", "C_BAD_DXF", "C_IFC_GEOM", "C_IFC_SCHEMA",
                     "C_IFC_NO_BODY", "C_MISSING_COLUMN", "C_MISSING_ARCHIVE"):
        assert required in serve.HC_FATAL_CODES, required
    for code in serve.HC_FATAL_CODES:
        e = _agent([code + ": detail"])
        assert asyncio.run(e.hc_gate()) == "bounce", code
    print("ok")


if __name__ == "__main__":
    main()
