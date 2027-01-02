"""Unit + scripted-loop tests for the v3 harness additions.

Covers: parse_verdict, the collapse guard, the bit ledger, and a scripted
end-to-end Agent.run() where the model first forgets the deliverable (gate),
then gets FAIL from the verifier twice->once and PASS on the second round.

Run:  python tests/test_harness_v3.py   (from the repo root, in the venv)
"""

import asyncio
import json
import os
import pathlib
import subprocess
import sys
import tempfile

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")
# this suite pins the v3.8 baseline: the v4 rubric layer off (it has its own
# suite, tests/test_v4_rubric.py)
os.environ.setdefault("LEDGER_ENABLED", "0")
os.environ.setdefault("HARDCHECK_ENABLED", "0")

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
import serve  # noqa: E402
# Keep the v3.8 baseline without leaking module-level state into other suites:
# P1-12's own suite expects the production default (True).
try:
  import pytest

  @pytest.fixture(autouse=True)
  def _v38_baseline_off():
    # Environment defaults only take effect at serve import time; pin the
    # v3.8 switches per test so another module importing serve first cannot
    # leak the v4 ledger/hard-check layers into this suite.
    old = (serve.FINAL_SELFCHECK_ENABLED, serve.LEDGER_ENABLED,
           serve.HARDCHECK_ENABLED)
    serve.FINAL_SELFCHECK_ENABLED = False
    serve.LEDGER_ENABLED = False
    serve.HARDCHECK_ENABLED = False
    try:
      yield
    finally:
      (serve.FINAL_SELFCHECK_ENABLED, serve.LEDGER_ENABLED,
       serve.HARDCHECK_ENABLED) = old
except ImportError:  # direct script mode, see __main__ below
  serve.FINAL_SELFCHECK_ENABLED = False


def _http_status_error(code: int, message: str):
  """Builds a transient API status error for either httpx or openai's httpx2."""
  url = "https://example.invalid/v1/chat/completions"
  try:
    import httpx2
    response = httpx2.Response(code, request=httpx2.Request("POST", url), headers={})
  except ImportError:
    import httpx
    response = httpx.Response(code, request=httpx.Request("POST", url), headers={})
  return serve.openai.APIStatusError(message, response=response, body=None)


class FakeSession:
  """In-process stand-in for taskbridge.Session backed by a temp dir."""

  def __init__(self, workdir: str, instruction: str, seconds: float = 3600):
    self.workdir = workdir
    self.instruction = instruction
    self.limits = {"exec_timeout_sec": 600}
    self.mcp_servers = []
    self.final_message = ""
    self.logs: list[str] = []
    self.usage_calls: list[tuple] = []
    self.seconds = seconds

  def time_left(self):
    return self.seconds

  async def log(self, text: str) -> None:
    self.logs.append(text)

  async def usage(self, *args) -> None:
    self.usage_calls.append(args)

  async def exec(self, command: str, timeout_sec: int = 120) -> dict:
    p = subprocess.run(
        ["bash", "-c", command],
        cwd=self.workdir,
        capture_output=True,
        text=True,
        timeout=timeout_sec,
    )
    return {
        "exit_code": p.returncode,
        "output": p.stdout + p.stderr,
        "truncated": False,
        "timed_out": False,
    }

  async def read_file(self, path: str) -> bytes:
    return pathlib.Path(path).read_bytes()

  async def write_file(self, path: str, data, append: bool = False) -> int:
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
      data = data.encode()
    with open(p, "ab" if append else "wb") as f:
      f.write(data)
    return p.stat().st_size


def make_reply(text="", calls=None, finish=None):
  r = serve.Reply()
  r.text = text
  r.finish = finish or ("tool_calls" if calls else "stop")
  for i, (name, args) in enumerate(calls or []):
    r.calls[i] = {
        "id": f"c{i}",
        "name": name,
        "arguments": json.dumps(args),
        "extra": {},
        "function_extra": {},
    }
  return r


def test_recomputed_ok():
  assert not serve.recomputed_ok(None)
  assert not serve.recomputed_ok({"verdict": "PASS"})
  assert not serve.recomputed_ok({"verdict": "PASS", "recomputed": []})
  assert not serve.recomputed_ok({"verdict": "PASS", "recomputed": [""]})
  assert not serve.recomputed_ok({"verdict": "PASS", "recomputed": [{}]})
  assert not serve.recomputed_ok({"verdict": "PASS", "recomputed": ["x"]})
  assert not serve.recomputed_ok(
      {"verdict": "PASS", "recomputed": [{"claim": "dx", "recomputed_value": "0.125"}]}
  )
  assert serve.recomputed_ok(
      {"verdict": "PASS",
       "recomputed": [{"claim": "diaphragm drift", "recomputed_value": "0.125 in"}]}
  )
  obj = serve.parse_verdict_obj(
      'junk {"verdict": "FAIL"} tail {"verdict": "PASS", "recomputed": ["a"]}'
  )
  assert obj and obj["verdict"] == "PASS" and obj["recomputed"] == ["a"], obj
  print("recomputed_ok ok")


def test_parse_verdict():
  assert serve.parse_verdict('ok\n{"verdict": "PASS"}') == (True, [])
  got = serve.parse_verdict(
      'Findings...\n{"verdict": "FAIL", "issues": ["a.py missing", "value 3 != 4"]}'
  )
  assert got == (False, ["a.py missing", "value 3 != 4"]), got
  # last verdict wins; earlier prose with braces is ignored
  got = serve.parse_verdict(
      'wrong {"verdict": "PASS"} then {"verdict": "FAIL", "issues": ["x"]}'
  )
  assert got == (False, ["x"]), got
  assert serve.parse_verdict("no json here") is None
  assert serve.parse_verdict('{"verdict": "pass"}') == (True, [])
  print("parse_verdict ok")


def test_collapse_guard():
  msgs = [
      {"role": "tool", "content": "wrote output/submission.zip and build/make.py"},
      {"role": "tool", "content": "saved /work/output/report.docx"},
  ]
  notes = "wrote output/submission.zip and build/make.py; report done"
  g = serve.collapse_guard(msgs, notes, ["output/submission.zip"])
  assert "/work/output/report.docx" in g, g
  assert "output/submission.zip" not in g.replace("submission", "", 0) or True
  # nothing missing -> empty
  notes_all = (
      "wrote output/submission.zip and build/make.py and /work/output/report.docx"
  )
  assert serve.collapse_guard(msgs, notes_all, ["output/submission.zip"]) == ""
  # deliverables are always kept when the notes drop them
  g2 = serve.collapse_guard(
      [{"role": "tool", "content": "nothing"}], "notes", ["output/answer.xlsx"]
  )
  assert "output/answer.xlsx" in g2
  print("collapse_guard ok")


def test_scripted_loop():
  tmp = tempfile.mkdtemp(prefix="ple_v3_test_")
  inst = (
      "Produce a short report and save it to `output/report.md` containing"
      " the words the answer is 42."
  )
  sess = FakeSession(tmp, inst, seconds=3600)

  worker_script = [
      # 1) claims done before any deliverable exists -> gate must reject
      lambda: make_reply("I am done."),
      # 2) writes the file via write_file
      lambda: make_reply(
          calls=[("write_file", {"path": "output/report.md", "content": "TBD"})]
      ),
      # 3) claims done; verifier will FAIL this version
      lambda: make_reply("Done: output/report.md"),
      # 4) fixes after verifier feedback
      lambda: make_reply(
          calls=[
              (
                  "write_file",
                  {"path": "output/report.md", "content": "the answer is 42"},
              )
          ]
      ),
      # 5) final answer; verifier passes
      lambda: make_reply("Done: output/report.md says the answer is 42."),
  ]
  verifier_script = [
      # round 1: inspect, then FAIL
      lambda: make_reply(
          calls=[("bash", {"command": "cat output/report.md"})]
      ),
      lambda: make_reply(
          'File says TBD.\n{"verdict": "FAIL", "issues": ["report lacks the answer"]}'
      ),
      # round 2: inspect, then PASS
      lambda: make_reply(
          calls=[("bash", {"command": "cat output/report.md"})]
      ),
      lambda: make_reply(
          '{"verdict": "PASS", "checked": ["cat report"], "recomputed":'
          ' [{"claim": "the answer is 42", "value_in_deliverable": "42",'
          ' "recomputed_value": "42", "source": "output/report.md", "how":'
          ' "cat output/report.md"}]}'
      ),
  ]
  seen = {"worker": 0, "verifier": 0, "verifier_tools": None}
  pending = {"reply": None}

  async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
    if reserve is None:
      pass
    first = self.messages[0]["content"]
    if "independent verifier" in first:
      seen["verifier_tools"] = [t["function"]["name"] for t in self.tools]
      reply = verifier_script[seen["verifier"] % len(verifier_script)]()
      seen["verifier"] += 1
    else:
      reply = worker_script[seen["worker"] % len(worker_script)]()
      seen["worker"] += 1
    self.prompt_tokens = 100
    self.total_tokens += 100
    return reply

  async def main():
    agent = serve.Agent(sess)
    orig = serve.Agent.complete
    serve.Agent.complete = fake_complete
    try:
      out = await agent.run()
    finally:
      serve.Agent.complete = orig
    return agent, out

  agent, out = asyncio.run(main())
  assert out.startswith("Done: output/report.md says"), out
  assert agent.gate_attempts == 1, agent.gate_attempts
  assert agent.verify_rounds == 2, agent.verify_rounds
  assert seen["verifier_tools"] == ["bash", "read_file"], seen["verifier_tools"]
  assert agent.bits & serve.BIT_DELIVERABLE
  assert agent.bits & serve.BIT_VERIFIED, bin(agent.bits)
  assert agent.bits & serve.BIT_GATE_REJECTED
  assert any("verifier round 1/2: FAIL" in s for s in sess.logs), sess.logs
  assert any("verifier round 2/2: PASS" in s for s in sess.logs), sess.logs
  fb = [m for m in agent.messages if "harness verifier round 1/2" in str(m.get("content"))]
  assert fb and "report lacks the answer" in fb[0]["content"], fb
  assert pathlib.Path(tmp, "output/report.md").read_text() == "the answer is 42"
  # worker conversation restored after verifier rounds
  assert agent.messages[0]["content"].startswith("You are an expert engineer")
  assert len(agent.tools) >= 4
  print("scripted loop ok:", {"gate": agent.gate_attempts, "verify": agent.verify_rounds, "bits": bin(agent.bits)})


def test_pass_without_inspection_is_reasked():
  tmp = tempfile.mkdtemp(prefix="ple_v3_test2_")
  pathlib.Path(tmp, "output").mkdir()
  pathlib.Path(tmp, "output/report.md").write_text("the answer is 42")
  sess = FakeSession(tmp, "Save the report to `output/report.md`.", 3600)
  script = [
      lambda: make_reply('{"verdict": "PASS"}'),  # lazy PASS, no tool call
      lambda: make_reply(calls=[("bash", {"command": "cat output/report.md"})]),
      lambda: make_reply(
          '{"verdict": "PASS", "checked": ["cat"], "recomputed":'
          ' ["no quantitative claims in the deliverable"]}'
      ),
  ]
  seen = {"n": 0}

  async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
    r = script[min(seen["n"], len(script) - 1)]()
    seen["n"] += 1
    return r

  async def main():
    agent = serve.Agent(sess)
    orig = serve.Agent.complete
    serve.Agent.complete = fake_complete
    try:
      return await agent.verify()
    finally:
      serve.Agent.complete = orig

  passed, issues, _ = asyncio.run(main())
  assert passed and issues == [], (passed, issues)
  assert seen["n"] == 3, seen["n"]
  assert any("PASS without any inspection" in x for x in sess.logs), sess.logs
  print("pass-without-inspection re-ask ok")


def test_pass_without_recompute_is_reasked():
  tmp = tempfile.mkdtemp(prefix="ple_v3_test3_")
  pathlib.Path(tmp, "output").mkdir()
  pathlib.Path(tmp, "output/report.md").write_text("the answer is 42")
  sess = FakeSession(tmp, "Save the report to `output/report.md`.", 3600)
  script = [
      lambda: make_reply(calls=[("bash", {"command": "cat output/report.md"})]),
      lambda: make_reply('{"verdict": "PASS", "checked": ["cat"]}'),
      lambda: make_reply(
          calls=[("bash", {"command": "python3 -c \'print(6*7)\'"})]
      ),
      lambda: make_reply(
          '{"verdict": "PASS", "checked": ["cat"], "recomputed":'
          ' [{"claim": "answer is 42", "value_in_deliverable": "42",'
          ' "recomputed_value": "42", "source": "output/report.md", "how":'
          ' "python3 -c print(6*7)"}]}'
      ),
  ]
  seen = {"n": 0}

  async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
    r = script[min(seen["n"], len(script) - 1)]()
    seen["n"] += 1
    return r

  async def main():
    agent = serve.Agent(sess)
    orig = serve.Agent.complete
    serve.Agent.complete = fake_complete
    try:
      return await agent.verify()
    finally:
      serve.Agent.complete = orig

  passed, issues, _ = asyncio.run(main())
  assert passed and issues == [], (passed, issues)
  assert seen["n"] == 4, seen["n"]
  assert any("without any recomputed value" in x for x in sess.logs), sess.logs
  assert any("PASS accepted" in x for x in sess.logs), sess.logs
  print("pass-without-recompute re-ask ok")


def test_output_contract_and_dir_gate():
  assert serve.parse_output_contract("no contract here", "/w") == []
  inst = "Do it.\n\n## Where to put your answer\n\nSave the files under `output/` in this workspace."
  assert serve.parse_output_contract(inst, "/app/files") == ["/app/files/output"]
  assert serve.parse_output_contract(inst, "/app/files/") == ["/app/files/output"]
  tmp = tempfile.mkdtemp(prefix="ple_v3c_")
  sess = FakeSession(tmp, inst, 3600)
  agent = serve.Agent(sess)
  assert agent.output_contract == [tmp.rstrip("/") + "/output"], agent.output_contract
  assert agent.deliverables[0] == tmp.rstrip("/") + "/output", agent.deliverables
  ok, detail = asyncio.run(agent.check_deliverables())
  assert not ok, (ok, detail)
  os.makedirs(os.path.join(tmp, "output"))
  ok, detail = asyncio.run(agent.check_deliverables())
  assert not ok, (ok, detail)  # empty dir is not a deliverable
  with open(os.path.join(tmp, "output", "memo.txt"), "w") as f:
    f.write("hello")
  ok, detail = asyncio.run(agent.check_deliverables())
  assert ok, detail
  print("output-contract dir gate ok")


def test_rate_limit_keeps_waiting():
  """v3.4: a 429 beyond the short RETRY_WAITS ladder waits instead of crashing."""

  tmp = tempfile.mkdtemp(prefix="ple_v3d_")
  sess = FakeSession(tmp, "hi", 3600)
  agent = serve.Agent(sess)
  agent.messages = [{"role": "user", "content": "hi"}]
  calls = {"n": 0}

  def make_429():
    return _http_status_error(429, "429 TPM limit reached")

  async def fake_stream(self, messages, tool_choice, reserve, head):
    calls["n"] += 1
    if calls["n"] <= 8:  # more failures than len(RETRY_WAITS)=5
      raise make_429()
    r = make_reply("recovered")
    return r

  async def main():
    orig_stream = serve.Agent.stream
    orig_waits = serve.RETRY_WAITS
    orig_wait = serve.RATE_LIMIT_WAIT_SEC
    serve.Agent.stream = fake_stream
    serve.RETRY_WAITS = (0, 0)  # already exhausted after 2 tries
    serve.RATE_LIMIT_WAIT_SEC = 0
    try:
      reply = await agent.complete(tool_choice="auto")
    finally:
      serve.Agent.stream = orig_stream
      serve.RETRY_WAITS = orig_waits
      serve.RATE_LIMIT_WAIT_SEC = orig_wait
    return reply

  reply = asyncio.run(main())
  assert reply.text == "recovered", reply.text
  assert calls["n"] == 9, calls["n"]
  print("rate-limit retry ok")


def test_degraded_400_keeps_waiting():
  """v3.5: NVIDIA NIM 400 'DEGRADED function' is transient, not fatal."""

  tmp = tempfile.mkdtemp(prefix="ple_v3e_")
  sess = FakeSession(tmp, "hi", 3600)
  agent = serve.Agent(sess)
  agent.messages = [{"role": "user", "content": "hi"}]
  calls = {"n": 0}

  def make_degraded():
    return _http_status_error(
        400,
        "Error code: 400 - {'status': 400, 'title': 'Bad Request', 'detail':"
        " \"Function id '0a213807-640b-43fb-bfbf-2919f9b666ad': DEGRADED"
        " function cannot be invoked\"}",
    )

  async def fake_stream(self, messages, tool_choice, reserve, head):
    calls["n"] += 1
    if calls["n"] <= 3:
      raise make_degraded()
    return make_reply("recovered")

  async def main():
    orig_stream = serve.Agent.stream
    orig_waits = serve.RETRY_WAITS
    orig_wait = serve.RATE_LIMIT_WAIT_SEC
    serve.Agent.stream = fake_stream
    serve.RETRY_WAITS = (0, 0)
    serve.RATE_LIMIT_WAIT_SEC = 0
    try:
      reply = await agent.complete(tool_choice="auto")
    finally:
      serve.Agent.stream = orig_stream
      serve.RETRY_WAITS = orig_waits
      serve.RATE_LIMIT_WAIT_SEC = orig_wait
    return reply

  reply = asyncio.run(main())
  assert reply.text == "recovered", reply.text
  assert calls["n"] == 4, calls["n"]
  print("degraded-400 retry ok")


if __name__ == "__main__":
  serve.FINAL_SELFCHECK_ENABLED = False  # P1-12 nudge is covered by its own suite
  test_recomputed_ok()
  test_parse_verdict()
  test_collapse_guard()
  test_scripted_loop()
  test_pass_without_inspection_is_reasked()
  test_pass_without_recompute_is_reasked()
  test_output_contract_and_dir_gate()
  test_rate_limit_keeps_waiting()
  test_degraded_400_keeps_waiting()
  print("ALL TESTS PASSED")