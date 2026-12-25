"""P1-38 B (QA R194/R195): generic MCP-first hint in the first-turn prompt.

Trigger: MCP tools are available after connect_mcp() (direct or catalog);
the hint teaches reading real records through the connected MCP tools first,
performing every requested write/filing/logging/recording/status/closure action
through the matching MCP tool, and mapping each action to an MCP call/result
before the final answer.  The hint must stay generic: it must not name any
task, product, server or tool from a specific benchmark task.  Tasks with no
MCP server (or a failed/empty connection) keep the original instruction
untouched.
"""
import asyncio
import json
import os
import sys
import tempfile

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import serve  # noqa: E402
from test_v4_rubric import FakeSession  # noqa: E402

MCP_FIRST = "MCP-first task rule"

# Task/product/server words that must NEVER be baked into the generic hint
# (QA R195 blocker B).  They may appear in a task's own instruction, never in
# the hint appended by the harness.
BANNED_HINT_TOKENS = (
    "nextcloud", "openproject", "commissioning", "wiki", "case tracking",
    "case_tracking", "work_package", "work package", "work_packages",
    "scheduling", "close the case", "document store", "apps__",
)


def _assert_generic_hint(hint: str):
  low = hint.lower()
  for token in BANNED_HINT_TOKENS:
    assert token not in low, (token, hint)


class _FakeMCPServer:
  """In-process stand-in for serve.MCPServer (no network)."""

  def __init__(self, session, spec):
    self.session = session
    self.spec = spec
    self.name = spec["name"]
    self.tools = list(spec.get("tools") or [])
    self.calls = []

  async def start(self):
    if self.spec.get("fail"):
      raise RuntimeError("mock connect failed")
    self.session.mock_calls = getattr(self.session, "mock_calls", [])
    self.session.mock_calls.append(("start", self.name))

  async def call(self, name, arguments):
    self.calls.append((name, arguments))
    self.session.mock_calls = getattr(self.session, "mock_calls", [])
    self.session.mock_calls.append(("call", self.name, name, arguments))
    return f"record:{name}:{json.dumps(arguments, sort_keys=True)}"


def _agent_with_servers(instruction, servers):
  tmp = tempfile.mkdtemp(prefix="ple_mcp_first_")
  sess = FakeSession(tmp, instruction, seconds=3600)
  sess.mcp_servers = servers
  ag = serve.Agent(sess)
  return ag, sess


def test_direct_mcp_first_hint_and_call_path():
  servers = [{
      "name": "apps",
      "url": "http://127.0.0.1:8000/mcp",
      "tools": [
          {"name": "read_record", "description": "Read a record",
           "inputSchema": {"type": "object", "properties": {"page": {"type": "string"}}}},
          {"name": "update_status", "description": "Update a status item",
           "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}}}},
      ],
  }]
  old = serve.MCPServer
  serve.MCPServer = _FakeMCPServer
  try:
    ag, sess = _agent_with_servers(
        "Read the project records and update the status item.", servers)
    section = asyncio.run(ag.connect_mcp())
    assert ag.mcp_prompt_mode == "direct", ag.mcp_prompt_mode
    assert "apps__read_record" in ag.mcp and "apps__update_status" in ag.mcp
    assert section.startswith("\n\nThe task also offers its own tools")
    hint = ag.mcp_first_hint()
    _assert_generic_hint(hint)
    assert "<server>__<tool>" in hint
    for token in ("read first through mcp", "act through mcp", "returned result",
                  "map each required action", "never hard-code",
                  "local filesystem", "write", "close"):
      assert token in hint.lower(), (token, hint)
    prompt = ag.initial_user_content()
    assert prompt.count(MCP_FIRST) == 1, prompt
    assert prompt.startswith("Read the project records")
    assert prompt.endswith(hint)
    # direct mode says nothing about the catalog helper tools
    assert "mcp_find" not in hint and "mcp_call" not in hint
    # direct call path reaches the mock server; no schema/key material leaked
    out = asyncio.run(ag.run_tool("apps__read_record", {"page": "p-1"}))
    assert out.startswith("record:read_record:"), out
    assert any(c[0] == "call" and c[2] == "read_record"
               for c in sess.mock_calls), sess.mock_calls
    # calling initial_user_content again returns the same single hint (never
    # appended to later turns or stacked)
    assert ag.initial_user_content().count(MCP_FIRST) == 1
  finally:
    serve.MCPServer = old


def test_catalog_mcp_first_hint_routing():
  # > 40k JSON tool schema triggers the catalog path (mcp_find + mcp_call)
  tools = [
      {"name": f"tool_{i:03d}", "description": "x" * 700,
       "inputSchema": {"type": "object", "properties": {"q": {"type": "string"}}}}
      for i in range(80)
  ]
  servers = [{"name": "apps", "url": "http://127.0.0.1:8000/mcp", "tools": tools}]
  old = serve.MCPServer
  serve.MCPServer = _FakeMCPServer
  try:
    ag, sess = _agent_with_servers(
        "Read the project records, save the memo, and complete the action.",
        servers)
    section = asyncio.run(ag.connect_mcp())
    assert ag.mcp_prompt_mode == "catalog", ag.mcp_prompt_mode
    names = {t["function"]["name"] for t in ag.tools}
    assert "mcp_call" in names and "mcp_find" in names
    assert section.startswith("\n\nThe task also offers its own tools, listed")
    hint = ag.mcp_first_hint()
    _assert_generic_hint(hint)
    assert "<server>__<tool>" in hint
    for token in ("mcp_find", "mcp_call", '{"tool":', "arguments",
                  "read first through mcp", "returned result"):
      assert token.lower() in hint.lower(), (token, hint)
    prompt = ag.initial_user_content()
    assert prompt.count(MCP_FIRST) == 1, prompt
    # catalog call path: mcp_find -> mcp_call reaches the mock server
    found = asyncio.run(ag.run_tool("mcp_find", {"query": "tool_000"}))
    assert "apps__tool_000" in found, found
    out = asyncio.run(ag.run_tool("mcp_call", {
        "tool": "apps__read_record", "arguments": {"page": "x"}}))
    assert out.startswith("error: no tool named"), out
    out2 = asyncio.run(ag.run_tool("mcp_call", {
        "tool": "apps__tool_000", "arguments": {"q": "v-1"}}))
    assert out2.startswith("record:tool_000:"), out2
  finally:
    serve.MCPServer = old


def test_no_mcp_and_failed_mcp_prompt_unchanged():
  instr = "Write a plain local summary file.  \n"  # trailing whitespace kept
  old = serve.MCPServer
  serve.MCPServer = _FakeMCPServer
  try:
    # no MCP servers at all -> exact original instruction, no hint
    ag, sess = _agent_with_servers(instr, [])
    assert asyncio.run(ag.connect_mcp()) == ""
    assert ag.mcp == {} and ag.mcp_prompt_mode == ""
    assert ag.initial_user_content() == instr
    assert MCP_FIRST not in ag.initial_user_content()

    # connection failure / 0 usable servers -> graceful skip, no crash/hint
    ag2, sess2 = _agent_with_servers(
        "Project records task",
        [{"name": "apps", "url": "http://127.0.0.1:1/mcp", "tools": [], "fail": True}])
    assert asyncio.run(ag2.connect_mcp()) == ""
    assert ag2.mcp == {} and ag2.mcp_prompt_mode == ""
    assert ag2.initial_user_content() == "Project records task"
    assert MCP_FIRST not in ag2.initial_user_content()
    assert any("MCP server apps unavailable" in x for x in sess2.logs), sess2.logs

    # IFC script task without MCP keeps its original IFC hint only (no MCP
    # hint appended; prompt snapshot unchanged for non-MCP tasks).
    ifc_instr = "Create output/solution.py and write model.ifc to sys.argv[1]."
    ag3, _ = _agent_with_servers(ifc_instr, [])
    assert asyncio.run(ag3.connect_mcp()) == ""
    ifc_prompt = ag3.initial_user_content()
    assert MCP_FIRST not in ifc_prompt
    assert ifc_prompt == ifc_instr.rstrip() + "\n\n" + serve.HC_IFC_API_HINT
  finally:
    serve.MCPServer = old


def test_task_like_instruction_prompt_snapshot():
  """A task instruction that itself mentions specific systems/tools still
  gets only the generic MCP-first hint; those task words never leak into the
  hint text."""
  instr = (
      "Review the DER Program's commissioning records, including the Program "
      "Office's case tracking and its commissioning wiki. Determine the "
      "inverter carried by each site per the actual installation records. "
      "File the witness test package in the Program Office's municipal "
      "commissioning folder in the document store, log a scheduling item in "
      "the case tracking, record the batch determination on the case, and "
      "close the case."
  )
  servers = [{
      "name": "apps",
      "url": "http://localhost:8000/mcp",
      "tools": [
          {"name": "upload_file", "description": "Upload/archive a file",
           "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}}},
          {"name": "update_item",
           "description": "Update item status, comment or journal",
           "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}}}},
          {"name": "add_item", "description": "Add an item to a case",
           "inputSchema": {"type": "object", "properties": {"case": {"type": "string"}}}},
          {"name": "read_page", "description": "Read a page",
           "inputSchema": {"type": "object", "properties": {"page": {"type": "string"}}}},
      ],
  }]
  old = serve.MCPServer
  serve.MCPServer = _FakeMCPServer
  try:
    ag, _ = _agent_with_servers(instr, servers)
    asyncio.run(ag.connect_mcp())
    hint = ag.mcp_first_hint()
    _assert_generic_hint(hint)
    prompt = ag.initial_user_content()
    assert prompt.startswith(instr.rstrip())
    assert prompt.count(MCP_FIRST) == 1
    snapshot_checks = [
        MCP_FIRST, "<server>__<tool>", "read first through mcp",
        "act through mcp", "map each required action", "returned result",
        "never hard-code", "local filesystem",
    ]
    for token in snapshot_checks:
      assert token.lower() in hint.lower(), (token, hint)
    # task words come from the user's instruction only, never the hint
    _assert_generic_hint(hint)
    # no answer/placeholder hard-coded in the hint
    for leak in ("SV-720", "TE-180K", "Lockmere", "Holcott", "Tresbay"):
      assert leak not in prompt, leak
    # all three hint constants are generic
    _assert_generic_hint(serve.MCP_FIRST_HINT_COMMON)
    _assert_generic_hint(serve.MCP_FIRST_HINT_DIRECT)
    _assert_generic_hint(serve.MCP_FIRST_HINT_CATALOG)
    # injected only from initial_user_content (once at first turn), never in
    # later turns / compaction / gate messages
    src = open(os.path.join(ROOT, "serve.py")).read()
    assert src.count("self.initial_user_content()") == 1
    assert src.count("self.mcp_first_hint()") == 1
    assert "mcp_first_hint()" in src[src.index("def initial_user_content"):]
  finally:
    serve.MCPServer = old


if __name__ == "__main__":
  test_direct_mcp_first_hint_and_call_path()
  test_catalog_mcp_first_hint_routing()
  test_no_mcp_and_failed_mcp_prompt_unchanged()
  test_task_like_instruction_prompt_snapshot()
  print("ok")
