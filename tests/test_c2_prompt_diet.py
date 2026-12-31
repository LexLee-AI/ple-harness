"""C2 R2: ON prompt diet is history hygiene; OFF is byte-identical."""
import asyncio
import copy
import hashlib
import json
import os
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import serve  # noqa: E402


class _Sess:
    def __init__(self):
        self.workdir = "/app/files/task"
        self.files = {}
        self.logs = []

    async def read_file(self, path):
        if path in self.files:
            return self.files[path]
        raise FileNotFoundError(path)

    async def write_file(self, path, data):
        self.files[path] = data if isinstance(data, bytes) else str(data).encode()

    async def log(self, text):
        self.logs.append(str(text))


def _agent():
    a = object.__new__(serve.Agent)
    a.session = _Sess()
    a.messages = []
    a.hc_last = None
    a.cfec_grader = None
    a.hc_log = []
    a.token_breakdown = []
    a._prompt_spooled = {}
    return a


def _msgs():
    big = "X" * 34000
    out = "R" * 10000
    return [
        {"role": "system", "content": "system"},
        {"role": "user", "content": "task"},
        {"role": "assistant", "content": "", "tool_calls": [{
            "id": "c1", "type": "function",
            "function": {"name": "write_file",
                         "arguments": json.dumps({"path": "output/solution.py",
                                                  "content": big})}}]},
        {"role": "tool", "tool_call_id": "c1", "content": out},
        {"role": "assistant", "content": "", "tool_calls": [{
            "id": "c2", "type": "function",
            "function": {"name": "bash",
                         "arguments": json.dumps({"command": "pytest -q"})}}]},
        {"role": "tool", "tool_call_id": "c2", "content": "recent-1"},
        {"role": "assistant", "content": "read"},
        {"role": "tool", "tool_call_id": "c3", "content": "recent-2"},
        {"role": "tool", "tool_call_id": "c4", "content": "recent-3"},
        {"role": "tool", "tool_call_id": "c5", "content": "recent-4"},
        {"role": "tool", "tool_call_id": "c6", "content": "recent-5"},
        {"role": "tool", "tool_call_id": "c7", "content": "recent-6"},
    ]


@pytest.fixture(autouse=True)
def _on(monkeypatch):
    monkeypatch.setattr(serve, "CFEC_PROMPT_DIET_ENABLED", True)
    monkeypatch.setattr(serve, "CFEC_PROMPT_KEEP_RECENT", 6)
    monkeypatch.setattr(serve, "CFEC_PROMPT_COMPACT_AT_TOKENS", 1000000)
    monkeypatch.setattr(serve, "CFEC_PROMPT_REASONING_KEEP_TURNS", 2)


def test_old_tool_args_elided_current_args_kept_and_result_spooled():
    a = _agent()
    msgs = _msgs()
    latest_args = msgs[4]["tool_calls"][0]["function"]["arguments"]
    asyncio.run(a._apply_prompt_diet(msgs))
    old_args = msgs[2]["tool_calls"][0]["function"]["arguments"]
    assert old_args.startswith("[elided tool args: tool=write_file")
    assert "sha256=" in old_args and "original_chars=34045" in old_args
    assert msgs[4]["tool_calls"][0]["function"]["arguments"] == latest_args
    assert "output spooled" in msgs[3]["content"]
    spooled = [p for p in a.session.files if "prompt_spool" in p]
    blobs = [a.session.files[p].decode() for p in spooled]
    assert any(b.startswith("R" * 100) for b in blobs)
    assert any('"content": "' + "X" * 100 in b for b in blobs)


def test_recent_tool_results_untouched():
    a = _agent()
    msgs = _msgs()
    asyncio.run(a._apply_prompt_diet(msgs))
    recent = [m for m in msgs if m.get("role") == "tool"][-6:]
    assert len(recent) == 6
    for m in recent:
        assert m["content"].startswith("recent-")


def test_duplicate_large_output_returns_unchanged_marker():
    a = _agent()
    msgs = _msgs()
    dup = "D" * 9000
    msgs[3]["content"] = dup
    msgs[7]["content"] = dup
    asyncio.run(a._apply_prompt_diet(msgs))
    assert "unchanged sha256=" in msgs[7]["content"]


def test_collapse_guard_message_is_preserved():
    a = _agent()
    msgs = _msgs()
    guard = "[collapse guard]\n- output/solution.py\n" + "G" * 2000
    msgs.insert(2, {"role": "user", "content": guard})
    asyncio.run(a._apply_prompt_diet(msgs))
    assert msgs[2]["content"] == guard


def test_compact_threshold_truncates_old_tool_results():
    a = _agent()
    msgs = _msgs()
    a._prompt_compact_at = 10
    import serve as _s
    old = _s.CFEC_PROMPT_COMPACT_AT_TOKENS
    _s.CFEC_PROMPT_COMPACT_AT_TOKENS = 10
    try:
        asyncio.run(a._apply_prompt_diet(msgs))
    finally:
        _s.CFEC_PROMPT_COMPACT_AT_TOKENS = old
    assert "output spooled" in msgs[3]["content"]


def test_token_breakdown_components_and_file():
    a = _agent()
    msgs = _msgs()
    reply = SimpleNamespace(usage=SimpleNamespace(
        prompt_tokens=1234, completion_tokens=56, total_tokens=1290,
        prompt_tokens_details=SimpleNamespace(cached_tokens=1000)))
    asyncio.run(a._record_token_breakdown(msgs, reply, 7))
    e = a.token_breakdown[0]
    assert e["request_index"] == 7 and e["turn_index"] == 7
    assert e["cum_prompt_tokens"] >= 0
    c = e["components"]
    assert c["system"] > 0 and c["task"] > 0
    assert c["tool_results"] > 0 and c["tool_args"] > 0
    assert c["cfec_evidence"] == 0
    assert e["input_tokens"] == 1234 and e["cache_tokens"] == 1000
    assert e["cached_tokens"] == 1000 and e["uncached_tokens"] == 234
    assert e["request_class"] == "main" and e["usage_source"] == "response.usage"
    assert e["total_tokens"] == 1290
    st = a.session.files.get(serve.CFEC_TOKEN_BREAKDOWN_FILE) or a.session.files.get(
        os.path.join(serve.STATE_DIR, serve.CFEC_TOKEN_BREAKDOWN_FILE))
    assert st and b"c2-token-breakdown/2" in st
    doc = json.loads(st.decode("utf-8") if isinstance(st, bytes) else st)
    assert doc["schema_version"] == "c2-token-breakdown/2"
    assert doc["requests"][0]["request_index"] == 7
    assert doc["summary"]["main_call_count"] == 1
    assert doc["summary"]["main_input_tokens_sum"] == 1234
    assert doc["invariants"]["cache_subset_of_input"] is True
    assert doc["alignment"]["status"] == "unverified"


def test_off_is_byte_identical_and_no_side_effect(monkeypatch):
    monkeypatch.setattr(serve, "CFEC_PROMPT_DIET_ENABLED", False)
    a = _agent()
    msgs = _msgs()
    before = json.dumps(msgs, sort_keys=True)
    out = asyncio.run(a._apply_prompt_diet(msgs))
    assert out is msgs
    assert json.dumps(msgs, sort_keys=True) == before
    assert a.session.files == {} and a.token_breakdown == []


def test_aux_round_cap_refuses_extra(monkeypatch):
    monkeypatch.setattr(serve, "CFEC_PROMPT_AUX_ROUND_CAP", 1)
    a = _agent()
    a._prompt_aux_calls = 1
    with pytest.raises(asyncio.TimeoutError):
        asyncio.run(a.aux_complete([{"role": "user", "content": "x"}], 10, 1))
    assert any("cap reached" in x for x in a.session.logs)


def test_old_reasoning_elided_recent_kept_and_spooled():
    a = _agent()
    msgs = _msgs()
    # Attach reasoning to four assistant turns: first two old, last two kept.
    asst = [i for i, m in enumerate(msgs) if m.get("role") == "assistant"]
    for k, i in enumerate(asst):
        msgs[i]["reasoning_content"] = ("REASON-" + str(k)) * 500
    kept = {i: msgs[i]["reasoning_content"] for i in asst[-2:]}
    asyncio.run(a._apply_prompt_diet(msgs))
    for i in asst[:-2]:
        r = msgs[i]["reasoning_content"]
        assert r.startswith("[reasoning elided: chars=") and "sha256=" in r
    for i, old in kept.items():
        assert msgs[i]["reasoning_content"] == old
    spool = [p for p in a.session.files if p.endswith(".reasoning.txt")]
    assert len(spool) == len(asst[:-2]) == 1


def test_token_breakdown_writer_never_truncates_json(monkeypatch):
    a = _agent()
    a.token_breakdown = [{"blob": "Z" * 260000}]
    # 260 KB JSON must still parse; previous [:240000] sliced it mid-string.
    reply = SimpleNamespace(usage=SimpleNamespace(
        prompt_tokens=1, completion_tokens=1, total_tokens=2))
    a.token_breakdown = []
    monkeypatch.setattr(serve, "CFEC_STATE_ARTIFACTS_ENABLED", True)
    asyncio.run(a._record_token_breakdown(_msgs(), reply, 1))
    st = a.session.files.get(os.path.join(serve.STATE_DIR, serve.CFEC_TOKEN_BREAKDOWN_FILE)) \
        or a.session.files.get(serve.CFEC_TOKEN_BREAKDOWN_FILE)
    assert st is not None
    json.loads(st.decode("utf-8") if isinstance(st, bytes) else st)


def test_token_breakdown_write_failure_is_explicit(monkeypatch):
    a = _agent()

    async def fail_state(name, text, strict=False):
        if strict:
            raise OSError("disk full")
        return None

    a.write_state = fail_state
    reply = SimpleNamespace(usage=SimpleNamespace(
        prompt_tokens=10, completion_tokens=2, total_tokens=12))
    asyncio.run(a._record_token_breakdown(_msgs(), reply, 1))
    assert "disk full" in a.token_breakdown_write_error
    assert any("CFEC_TOKEN_BREAKDOWN_WRITE_ERROR" in x for x in a.session.logs)
    assert any(str(e).startswith("token_breakdown.json:")
               for e in a.state_write_errors)


def test_spool_write_failure_keeps_original_content_and_counts():
    a = _agent()
    msgs = _msgs()
    msgs[2]["reasoning_content"] = "Q" * 3000
    asst = [i for i, m in enumerate(msgs) if m.get("role") == "assistant"]
    msgs[asst[0]]["reasoning_content"] = "REASON-" * 800
    args_before = msgs[2]["tool_calls"][0]["function"]["arguments"]
    out_before = msgs[3]["content"]

    async def fail_state(name, text, strict=False):
        raise OSError("spool disk full")

    a.write_state = fail_state
    asyncio.run(a._apply_prompt_diet(msgs))
    assert msgs[2]["tool_calls"][0]["function"]["arguments"] == args_before
    assert msgs[3]["content"] == out_before
    assert msgs[asst[0]]["reasoning_content"] == "REASON-" * 800
    assert a._prompt_spool_errors >= 2
    assert any("CFEC_PROMPT_SPOOL_WRITE_ERROR" in x for x in a.session.logs)


def test_compact_threshold_uses_previous_usage_not_post_diet_chars(monkeypatch):
    monkeypatch.setattr(serve, "CFEC_PROMPT_COMPACT_AT_TOKENS", 50000)
    a = _agent()
    msgs = _msgs()
    msgs[3]["content"] = "S" * 1000  # small old result, below large-output cut
    a.prompt_tokens = 12000  # last real usage below threshold -> no compact
    asyncio.run(a._apply_prompt_diet(msgs))
    assert msgs[3]["content"] == "S" * 1000
    a2 = _agent()
    msgs2 = _msgs()
    msgs2[3]["content"] = "S" * 1000
    a2.prompt_tokens = 60000  # real previous prompt_tokens >= 45k -> compact
    asyncio.run(a2._apply_prompt_diet(msgs2))
    assert msgs2[3]["content"].startswith("unchanged sha256=")
    assert "prompt_spool" in msgs2[3]["content"]


def test_token_breakdown_error_surfaces_in_state_manifest(monkeypatch):
    from unittest import mock as _mock
    a = _agent()
    a.state_write_errors = ["token_breakdown.json: disk full"]
    with _mock.patch.object(serve, "CFEC_STATE_ARTIFACTS_ENABLED", True):
        asyncio.run(a.write_state("cfec_metrics.json", "{}"))
    mpaths = [p for p in a.session.files if p.endswith("cfec_state_manifest.json")]
    assert mpaths
    man = json.loads(a.session.files[mpaths[0]].decode("utf-8"))
    assert any(str(e).startswith("token_breakdown.json:") for e in man["errors"])
    assert man["export_ok"] is False
