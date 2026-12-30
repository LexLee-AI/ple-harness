"""C2 R1: undefined-before-assignment gate + fatal blocks plan-only final."""
import asyncio
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import serve  # noqa: E402


C1_FINAL = Path(
    "/home/user/Doubao/chats/38460983693620994/c1_runs/52722460022/artifacts/"
    "data-hall-mep-routing-offset/files/app/files/"
    "dc_model__hall_seed005_d100__mep_routing/output/solution.py")


def _synthetic_c1(use_line=125, assign_line=153):
    lines = ["def main():"]
    while len(lines) < use_line - 1:
        lines.append("    pass")
    lines.append("    rep = IfcShapeRepresentation(ContextOfItems=body_ctx)")
    while len(lines) < assign_line - 1:
        lines.append("    pass")
    lines.append("    body_ctx = project")
    lines.append("    return rep")
    return "\n".join(lines) + "\n"


@pytest.fixture(autouse=True)
def _evidence_on(monkeypatch):
    monkeypatch.setattr(serve, "CFEC_EVIDENCE_ENABLED", True)


def test_c1_shape_reports_exact_first_use_line():
    info = serve.Agent._undefined_before_assignment(_synthetic_c1())
    assert info["name"] == "body_ctx"
    assert info["line"] == "125"
    assert info["first_assign_line"] == 153
    assert info["error"] == "undefined-before-assignment: body_ctx (line 125)"
    assert "C_PY_UNDEFINED_BEFORE_ASSIGNMENT" in serve.Agent._syntax_defect(info)


@pytest.mark.skipif(not C1_FINAL.exists(), reason="C1 final run fixture absent")
def test_real_c1_final_line_125():
    info = serve.Agent._undefined_before_assignment(
        C1_FINAL.read_text(encoding="utf-8"), str(C1_FINAL))
    assert info and info["line"] == "125" and info["name"] == "body_ctx"
    assert info["first_assign_line"] == 153


@pytest.mark.parametrize("src", [
    "def f(x):\n    return x + 1\n",
    "g = 1\ndef f():\n    global g\n    return g\n",
    "def f():\n    x = 1\n    def g():\n        nonlocal x\n        x = 2\n    return g()\n",
    "def f():\n    for i in range(3):\n        print(i)\n",
    "def f():\n    with open('x') as fh:\n        return fh.read()\n",
    "def f():\n    x = 1\n    x = x + 1\n    return x\n",
    "def f():\n    try:\n        v = 1\n    except Exception as e:\n        return e\n    return v\n",
    "def f(items):\n    return [y for y in items if y]\n",
    "def f():\n    def g():\n        return later\n    later = 1\n    return g()\n",
])
def test_legal_constructs_have_no_false_positive(src):
    assert serve.Agent._undefined_before_assignment(src) is None


class _Sess:
    def __init__(self, files):
        self.files = files
        self.workdir = "/app/files/task"
        self.logs = []

    async def read_file(self, path):
        if path in self.files:
            return self.files[path]
        raise FileNotFoundError(path)

    async def write_file(self, path, data):
        self.files[path] = data if isinstance(data, bytes) else str(data).encode()

    async def log(self, text):
        self.logs.append(str(text))


def _agent(sess):
    a = object.__new__(serve.Agent)
    a.session = sess
    a.deliverables = ["/app/files/task/output/solution.py"]
    a.hc_snapshot = None
    a.hc_last = None
    a.cfec_grader = None
    a.hc_log = []
    a._syntax_final_rejected = False
    a._plan_only_final_accepted = False
    return a


def test_latest_python_error_integrates_undefined_gate():
    src = _synthetic_c1().encode()
    sess = _Sess({"/app/files/task/output/solution.py": src})
    info = asyncio.run(_agent(sess)._latest_python_syntax_error())
    assert info and info["line"] == "125"
    assert info["error"].startswith("undefined-before-assignment")


def test_fatal_blocks_plan_only_and_preserves_defects():
    a = _agent(_Sess({}))
    a.hc_last = {"defects": ["C_SOLUTION_CRASH: boom", "C_MEP_UNVERIFIED: x"]}
    asyncio.run(a._mark_plan_only_final_accepted(
        "ifc_selfstop_budget_exhausted", "plan only", "stop"))
    assert a._plan_only_final_accepted is False
    assert "C_SOLUTION_CRASH" in a._final_accept_blocked_reason
    assert a.hc_last["defects"] == ["C_SOLUTION_CRASH: boom",
                                    "C_MEP_UNVERIFIED: x"]
    assert any(e["event"] == "final_accept_blocked" for e in a.hc_log)


def test_no_fatal_keeps_old_accept_path():
    a = _agent(_Sess({}))
    a.hc_last = {"defects": ["P2_NOTE: benign"]}
    asyncio.run(a._mark_plan_only_final_accepted(
        "ifc_selfstop_budget_exhausted", "plan only", "stop"))
    assert a._plan_only_final_accepted is True
    assert a._final_accept_blocked_reason == ""


def test_off_does_not_change_plan_only(monkeypatch):
    monkeypatch.setattr(serve, "CFEC_EVIDENCE_ENABLED", False)
    a = _agent(_Sess({}))
    a.hc_last = {"defects": ["C_SOLUTION_CRASH: boom"]}
    asyncio.run(a._mark_plan_only_final_accepted("src", "plan", "stop"))
    assert a._plan_only_final_accepted is True
