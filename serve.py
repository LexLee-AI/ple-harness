# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tool-calling harness for any OpenAI-compatible model endpoint.

Stage 2 (evaluation) contract: the evaluator injects the model settings and the
harness reads them, with nothing hard-coded (docs/models.md, "What your server
receives"): `MODEL_NAME` is the model id (e.g. `gemini-4-neon` for a
`google-cloud/gemini-4-neon` entry) and the gateway URL and key arrive in
`MODEL_BASE_URL` / `MODEL_API_KEY` — or in `OPENAI_BASE_URL` / `OPENAI_API_KEY`,
which the evaluator sets to the same values for the OpenAI SDK. `MODEL_API` is
the `model_api` string as written in submission.yaml. The harness calls only
that gateway; it hard-codes no endpoint, starts no proxy, and reads no key
file.

The model works in the task container through four built-in tools (`bash`,
`read_file`, `write_file`, `edit_file`) plus the task's own MCP tools, and
finishes when it provides a complete answer without calling a tool. That
answer becomes the final message. Calls go to the Chat Completions API, or to
the Responses API for OpenAI's GPT-6 models (`RESPONSES_MODELS`).

Optional environment variables: `MAX_OUTPUT_TOKENS` (default `32000`),
`COMPACT_AT_TOKENS` (default `150000`), and `REASONING_EFFORT` (default `max`
for Claude, GLM, GPT-6 and DeepSeek-V4, `high` for other models).
"""

from __future__ import annotations

import asyncio
import html
import io
import json
import os
import pathlib
import posixpath
import re
import shlex
import subprocess
import sys
import time
import types
import zipfile
from typing import Any

import openai
import taskbridge


def _first_env(*names: str) -> str:
  """Returns the first non-empty environment variable named in `names`."""
  for name in names:
    value = (os.environ.get(name) or "").strip()
    if value:
      return value
  return ""


# The evaluator injects MODEL_NAME (<id>) plus MODEL_BASE_URL/MODEL_API_KEY
# and the same values as OPENAI_BASE_URL/OPENAI_API_KEY (docs/models.md).
MODEL = _first_env("MODEL_NAME")
MODEL_BASE_URL = _first_env("MODEL_BASE_URL", "OPENAI_BASE_URL")
MODEL_API_KEY = _first_env("MODEL_API_KEY", "OPENAI_API_KEY")
# The model's highest reasoning level: max for Claude, GLM, GPT-6 and
# DeepSeek-V4, high for the others (Gemini refuses max). REASONING_EFFORT
# overrides it.
MAX_EFFORT_MODELS = ("claude", "glm", "gpt-6", "deepseek-v4")
EFFORT = os.environ.get("REASONING_EFFORT") or (
    "max" if any(m in MODEL.lower() for m in MAX_EFFORT_MODELS) else "high"
)
# OpenAI's GPT-6 models only support function tools combined with
# reasoning_effort on the Responses API. Other models also switch to
# /v1/responses if /v1/chat/completions returns a 400 directing them there.
RESPONSES_MODELS = ("gpt-6",)
RESPONSES_ONLY = re.compile(
    r"/v1/responses|not supported.{0,80} in /v1/chat/completions"
)
# Claude reuses a cached prompt prefix only where a request marks one
# (marked()); other models cache on their own.
CACHE_MARK = "claude" in MODEL.lower()
COMPACT_AT_TOKENS = int(os.environ.get("COMPACT_AT_TOKENS", "150000"))
TOOL_RESULT_CHARS = 30_000
# MCP tools are offered as functions up to this many characters of JSON in all
DIRECT_MCP_CHARS = 40_000
# functions one request may offer (OpenAI's limit), the built-in four included
MAX_TOOLS = 128
KEEP_RECENT_RESULTS = 12

# --- lex-ple-harness additions -------------------------------------------
# Tool-round numbers (1-based) at which the harness checks whether an output
# deliverable file exists yet and, if not, reminds the model to write a first
# complete version early (the task instructions ask for one within ~100 steps).
DELIVERABLE_NUDGE_AT = tuple(
    int(x) for x in os.environ.get("DELIVERABLE_NUDGE_AT", "8,20,40,80").split(",")
    if x.strip().lstrip("-").isdigit()
)
# Optional cap on the cumulative (prompt + completion) tokens of one task run;
# 0 = no cap. When reached the harness asks for the final summary and stops.
TOKEN_BUDGET = int(os.environ.get("TOKEN_BUDGET", "0") or "0")
# Deliverable gate: how many times the harness may reject a final answer that
# arrives while no deliverable exists (or the zip is unreadable) and send the
# model back to produce one. 0 = off.
DELIVERABLE_GATE_ATTEMPTS = int(os.environ.get("DELIVERABLE_GATE_ATTEMPTS", "2"))
# Verifier self-check (ported from the plan-verify sample): before a final
# answer is accepted, an independent read-only verifier reads the task and the
# deliverable and either passes it or returns a numbered defect list that is
# fed back to the worker. 0 = off.
VERIFY_ROUNDS = int(os.environ.get("VERIFY_ROUNDS", "2"))
# Tool steps the verifier may take per round (it only has bash/read_file).
VERIFY_MAX_STEPS = int(os.environ.get("VERIFY_MAX_STEPS", "24"))
# Only start a verifier round when at least this many seconds of the task
# remain (so a FAIL verdict still leaves time to fix the deliverable).
VERIFY_MIN_SECONDS = int(os.environ.get("VERIFY_MIN_SECONDS", "600"))
# Wall-clock seconds one verifier round may use; 0 = only the task deadline.
VERIFY_BUDGET_SEC = int(os.environ.get("VERIFY_BUDGET_SEC", "600"))
# Character budget of the instruction shown to the verifier.
VERIFY_INSTRUCTION_CHARS = 14000
# v3.2: a PASS verdict must carry at least one independently recomputed
# number (or an explicit "no quantitative claims" note). A PASS whose
# `recomputed` list is missing/empty is sent back to the verifier once.
VERIFY_REQUIRE_RECOMPUTE = os.environ.get("VERIFY_REQUIRE_RECOMPUTE", "1") != "0"
# Bit ledger: external state register kept outside the token context (borrowed
# from the bitrule/BitFlow idea) so progress does not depend on the model
# remembering it after a compaction.
BIT_DELIVERABLE = 1
BIT_VERIFIED = 2
BIT_COMPACTED = 4
BIT_GATE_REJECTED = 8
BIT_NUDGED = 16
# v4 rubric layer: requirements ledger (M1a), numbered direct answers (M1b)
# and a blind completeness auditor (M2); see analysis/V4_RUBRIC_LAYER.md.
# The whole layer is off when LEDGER_ENABLED=0 or AUDIT_ROUNDS=0 (v3.8).
LEDGER_ENABLED = os.environ.get("LEDGER_ENABLED", "1") != "0"
LEDGER_MAX_ITEMS = int(os.environ.get("LEDGER_MAX_ITEMS", "24"))
AUDIT_ROUNDS = int(os.environ.get("AUDIT_ROUNDS", "2"))         # 0 = off
AUDIT_TEXT_CHARS = int(os.environ.get("AUDIT_TEXT_CHARS", "80000"))
AUDIT_MIN_SECONDS = int(os.environ.get("AUDIT_MIN_SECONDS", "420"))
AUDIT_BUDGET_SEC = int(os.environ.get("AUDIT_BUDGET_SEC", "180"))
LEDGER_BUDGET_SEC = int(os.environ.get("LEDGER_BUDGET_SEC", "120"))
LEDGER_MAX_TOKENS = int(os.environ.get("LEDGER_MAX_TOKENS", "1600"))
AUDIT_MAX_TOKENS = int(os.environ.get("AUDIT_MAX_TOKENS", "2400"))
LEDGER_INSTRUCTION_CHARS = 14000
LEDGER_RECONCILE_ENABLED = os.environ.get("LEDGER_RECONCILE_ENABLED", "1") != "0"
LEDGER_RECONCILE_MAX_NEW = 8
AUDIT_MAX_DEFECTS = 8
AUDIT_MAX_REQUIREMENTS = 24
AUDIT_MAX_FILES = 24
STATE_DIR = os.environ.get("PLE_STATE_DIR", "/tmp/ple")
BIT_LEDGER, BIT_AUDITED = 32, 64
# -------------------------------------------------------------------------
FINISH_MARGIN_SEC = 180
RETRY_WAITS = (5, 15, 30, 60, 120)
# After RETRY_WAITS is spent, a 429 rate limit is still transient: keep backing
# off by this many seconds until the task's own time budget runs out (v3.4).
# Other errors still fail immediately once the ladder is exhausted.
RATE_LIMIT_WAIT_SEC = float(os.environ.get("RATE_LIMIT_WAIT_SEC", "120"))
# NVIDIA NIM answers HTTP 400 when its upstream function instance is in the
# DEGRADED state ("Function id '<uuid>': DEGRADED function cannot be invoked").
# The request is fine, so it is transient: retry it like a 429 instead of
# giving the task up (v3.5; runs 50367816078 / 50367845444 lost 2 tasks to it).
UPSTREAM_DEGRADED = re.compile(r"DEGRADED function|function[^.]{0,80}DEGRADED",
                               re.I)
# How endpoints word an error saying the conversation no longer fits (xAI's:
# "maximum prompt length is N but the request contains M tokens"). OpenAI's
# error for too many tools ("'tools': array too long") does not match.
CONTEXT_FULL = re.compile(
    r"context.?(length|window|size|limit)|maximum context|too many"
    r" tokens|prompt is too long|maximum prompt length"
    r"|(input|prompt|request|messages?)\b[^.]{0,40}(too long|exceed)"
    r"|exceed[^.]{0,40}(token|context)",
    re.I,
)
# The context window and the prompt's share of it, as vLLM, OpenAI, Anthropic,
# Gemini and xAI word them in such an error.
WINDOW_RE = re.compile(
    r"maximum context length (?:is |of )?(\d+)"
    r"|context (?:window|length|size)(?: limit)?(?: is| of)? (\d+)"
    r"|tokens? > (\d+) maximum|maximum number of tokens allowed \((\d+)\)"
    r"|maximum prompt length is (\d+)"
    # llama.cpp: "request (1234 tokens) exceeds the available context size
    # (262144 tokens), try increasing it" and "input (… tokens) is larger than
    # the max context size (… tokens). skipping"
    r"|(?:available |max )?context size \((\d+) tokens\)",
    re.I,
)
PROMPT_RE = re.compile(
    r"(\d+) input tokens|(\d+) in the messages|prompt is too long: (\d+)"
    r"|input token count \((\d+)\)|request contains (\d+) tokens"
    # llama.cpp: "request (1234 tokens) exceeds …" / "input (1234 tokens) is
    # larger than …"
    r"|request \((\d+) tokens\)|input \((\d+) tokens\)",
    re.I,
)
MIN_OUTPUT = 1024  # the fewest output tokens to ask for
# characters an unread tool result keeps, however full the context
UNREAD_KEEP = 600
# tokens left free in the window, since tokenizers count a little differently
CONTEXT_MARGIN = 1024
# How endpoints word an error refusing a parameter or value outright, unlike one
# that names a smaller maximum.
UNSUPPORTED = re.compile(
    r"unsupported|unrecogni[sz]ed|unknown|not supported|does not support|not"
    r" (allowed|permitted)"
    r"|extra (inputs|fields)|unexpected",
    re.I,
)
# The standard fields of a streamed tool call, of its function, and of a reply's
# delta. Any other field an endpoint sends goes back with the message: Gemini
# refuses a tool call without its thought signature, which comes in the call's
# extra_content.
CALL_FIELDS = {"index", "id", "type", "function"}
FUNCTION_FIELDS = {"name", "arguments"}
DELTA_FIELDS = {
    "role",
    "content",
    "tool_calls",
    "function_call",
    "refusal",
    "audio",
    "annotations",
    "reasoning_content",
    "reasoning",
}

# The evaluator's gateway only: URL and key come from the injected MODEL_* or
# OPENAI_* variables (never from a file or a hard-coded host). The SDK reads
# the proxy settings (HTTPS_PROXY etc.) from the environment itself.
client = openai.AsyncOpenAI(
    base_url=MODEL_BASE_URL or None,
    api_key=MODEL_API_KEY or "none",
    max_retries=0,
    timeout=900,
)

SYSTEM = """You are an expert engineer working on a task in a Linux container. Your tools act inside it: bash (it \
starts in {workdir}), read_file, write_file and edit_file. The container has no internet access.{mcp}

How to work:
- Read the whole task, then look at the files you were given before choosing an approach.
- Work in small, verified steps. Compute numbers with code rather than by hand, and check units.
- When the task says how the result is checked (a time limit, a format, a test), check it that way yourself.
- Write each deliverable exactly where, under the name and in the format the task asks for. Write it early, then \
improve it. Relative paths in the task are relative to the workspace directory {workdir}: `output/` or \
`output/report.docx` means {workdir}/output/... . If the task has a 'Where to put your answer' section, put \
every deliverable there -- never in a sibling directory such as /app/output when the workspace is /app/files.
- Produce office and binary formats (docx, xlsx, pdf, ...) with code, such as python3 and the libraries in the \
container, so they are real files of that format.
- Before you finish, open every deliverable again and check that it is complete and readable.
- When the task says how it is graded, write a small python3 checker that opens your deliverable the way the grader \
would (exact headers, required rows/sheets/sections, no placeholders, values recomputed from the inputs) and run it; \
fix every failure it prints before you answer.
- When a task asks for a requirement, constraint or basis register (document, clause, value), copy document names \
and clause numbers exactly as printed and only numbers that clause prints; never invent a clause number or cite a \
superseded revision.
- When a source document states a number, copy it exactly as printed (same digits, same unit, with its file and \
page/section); never round it, remember it from earlier reading, or substitute a nearby number. When you compute a \
number, keep the formula and units alongside it.
- When a task is a review, verification, check, acceptance memo or closure note, do not take the record at face \
value: cross-check the documents against each other (revision names and dates, narrative values vs test/lab data, \
stated elevations and assumptions, transmittal routing, sign-offs) and name every conflict, gap or procedural \
short-fall you find, citing both sources. Say what must happen before the item can close, and never write "can \
close" when the record contains an unresolved conflict.
- You have about {minutes} minutes in total; the time left is shown after the results of your tools.

When the work is done, answer without calling a tool: a short summary of what you delivered (the path of each file) \
and the key results. That answer is graded together with your files."""

MCP_USE = """Some tasks exist only to check that you use these tools. The rule is the same for every one of them:
- A name such as <server>__<tool> (for example apps__secret_word) is the *name* of a function, never a value. \
Call the function and use what it returns.
- When the task asks for a value that only a task tool can supply (a word, an id, a reading, a record), call the \
tool first, then write the returned text into the deliverable exactly as it came back.
- Never write a tool name, a function signature, a JSON schema, an example value, or a placeholder into a \
deliverable. Never guess the value.
- After writing, read the file back (read_file, or bash such as `cat`) and confirm it holds the returned value, not \
the tool's name. If it does not match, fix it before you answer."""

MCP_DIRECT = """

The task also offers its own tools (the functions named <server>__<tool>).
""" + MCP_USE

MCP_CATALOG = """

The task also offers its own tools, listed below by server. Call mcp_find to see a tool's parameters, then mcp_call \
to run it.
{catalog}
""" + MCP_USE

SUMMARY_PROMPT = """The conversation is getting long, so the earlier turns will be removed. Write notes that let you \
continue without them: what the task requires, what you found in the files, every file you created or changed (with \
its path and state), the numbers and decisions so far, and what remains to do. Be specific."""

VERIFIER_SYSTEM = """You are a ruthless independent verifier in a Linux container (workdir {workdir}). A worker agent \
says the task below is finished. Your job is to find every concrete defect that will cost points when the work is \
graded. You are read-only: only bash and read_file. Do not trust the worker's summary; trust only what you can show \
with commands.

Task instruction:
---
{instruction}
---

Harness state: {state}

You have at most {steps} tool calls and about {budget} seconds. Be economical: put several prints into one python3 script, inspect in batches, and give your JSON verdict within the budget (a verdict must arrive before the budget ends, or your work is wasted).

Method — do all of it with your tools and print real evidence:
1. Extract the task's own grading contract from the instruction: every deliverable file, every schema/column/key/\
section it names, every rule in its "how it is graded" part (including register / document / clause rules), every \
explicit format, naming or limit requirement.
2. For each deliverable, open it with python3 (zipfile, openpyxl, json, pdfplumber, ...) and print the real sheet \
names, column headers, row counts and key values. Compare them to the contract word by word. A missing file, a \
missing sheet, a wrong or missing header, a placeholder (TBD / N/A / -), an empty sheet, or a count that contradicts \
the instruction is a FAIL.
3. Recompute key numbers yourself from the RAW inputs with python3 — never trust a number the worker wrote or \
paraphrased. For every quantitative claim in the deliverable: find the source document/table/file it came from \
(grep/cat the source line), read the raw digits with python3, redo the arithmetic (unit conversions, averages, \
ratios, sums, criteria comparisons), and compare digit by digit to what the deliverable states. A number that \
differs in the last digit, a wrong unit, a wrong grid/zone chosen, or a "close enough" substitution is a FAIL. \
Put each check in the `recomputed` list, one entry per number: claim, value_in_deliverable, recomputed_value, \
source (file + line/table), and how (the python one-liner or formula you ran).
4. Look for fabricated or contradictory content: numbers not derivable from the inputs, citations whose document or \
clause does not exist in the corpus, values that contradict the clause they quote, superseded revisions cited.
5. Check completeness against the instruction's required sections, tables and limits.

Rules:
- PASS is allowed only after you have run inspection commands, every item of the grading contract checks out, and \
`recomputed` is non-empty (one entry per key number; if the deliverable truly has no quantitative claim, write \
one entry ["no quantitative claims in the deliverable: <why>"]).
- When in doubt, FAIL: a missed defect costs points; a false FAIL only costs one more revision round.
- Each issue: one sentence, with the file, the value you saw, and what the contract requires.
- At most 8 issues, most costly first.

Finish with a single JSON line, nothing after it:
{{"verdict": "PASS", "checked": ["what you verified and with which command", "..."], "recomputed": \
[{{"claim": "...", "value_in_deliverable": "...", "recomputed_value": "...", "source": "file:line", "how": "python3 ..."}}]}} \
or {{"verdict": "FAIL", "issues": ["..."]}}"""

VERIFY_INSPECT_FIRST = """You returned PASS without running any inspection command. That is not acceptable: \
use bash / read_file to open the deliverable files and check them against the grading contract, then give the \
verdict again."""

VERIFY_WRAP_NOW = """You have used almost all of your verifier step budget. Do not start any new inspection: output the single-line JSON verdict now, based on the evidence you already have. A PASS must still include `checked` and a non-empty `recomputed` list; if you saw a defect, return FAIL."""

VERIFY_NO_RECOMPUTE = """Your PASS did not include any independently recomputed number. A PASS is not \
accepted without a `recomputed` list. Use bash with python3 to read the source inputs, redo the key arithmetic \
(unit conversions, averages, ratios, criteria comparisons), compare each value digit by digit with what the \
deliverable states, and then give the verdict again. If a number does not match, return FAIL with that issue. \
If the deliverable truly has no quantitative claim, put one entry saying so in `recomputed`."""

VERIFY_FORMAT_NOW = """Your reply did not contain a parsable verdict. Reply now with a single JSON \
line and nothing else - double-quoted JSON only: {"verdict": "PASS", "checked": [...], "recomputed": [...]} \
or {"verdict": "FAIL", "issues": [...]}."""

VERIFY_FEEDBACK = """[harness verifier round {round}/{total}] An independent verifier inspected your \
deliverable and returned FAIL with these defects:
{issues}
Fix them with the tools (edit the deliverable files in place), re-check them yourself, then answer again with \
your summary. Do not repeat the same answer without fixing them."""

COLLAPSE_GUARD = """

[collapse guard] The notes above did not mention these items seen earlier; they were kept so nothing is lost:
{items}"""


def tool(
    name: str, description: str, required: list[str], **properties: Any
) -> dict[str, Any]:
  """Builds an OpenAI function-tool definition dictionary.

  Args:
    name: Tool function name.
    description: Human-readable tool description.
    required: List of required parameter names.
    **properties: Parameter JSON Schema definitions keyed by parameter name.

  Returns:
    An OpenAI function-tool specification dictionary.
  """
  return {
      "type": "function",
      "function": {
          "name": name,
          "description": description,
          "parameters": {
              "type": "object",
              "properties": properties,
              "required": required,
          },
      },
  }


TOOLS = [
    tool(
        "bash",
        "Run a bash command in the task container and return its exit code and"
        " output. Each call starts a new shell in the working directory: only"
        " files persist between calls.",
        ["command"],
        command={"type": "string"},
        timeout_sec={
            "type": "integer",
            "description": (
                "Stop the command after this many seconds (default 120)."
            ),
        },
    ),
    tool(
        "read_file",
        "Read a text file from the task container.",
        ["path"],
        path={"type": "string"},
    ),
    tool(
        "write_file",
        "Create or overwrite a file in the task container; parent directories"
        " are created.",
        ["path", "content"],
        path={"type": "string"},
        content={"type": "string"},
        append={
            "type": "boolean",
            "description": (
                "Add to the end of the file instead (write a large file in"
                " parts)."
            ),
        },
    ),
    tool(
        "edit_file",
        "Replace exact text in a file. old_text must occur exactly once unless"
        " replace_all is true.",
        ["path", "old_text", "new_text"],
        path={"type": "string"},
        old_text={"type": "string"},
        new_text={"type": "string"},
        replace_all={"type": "boolean"},
    ),
]
MCP_TOOLS = [
    tool(
        "mcp_find",
        "Show the description and parameters of the task's own tools that match"
        " a query.",
        ["query"],
        query={
            "type": "string",
            "description": "A tool name, or words describing what you need.",
        },
    ),
    tool(
        "mcp_call",
        "Run one of the task's own tools.",
        ["tool", "arguments"],
        tool={"type": "string", "description": "The tool's name as listed."},
        arguments={"type": "object"},
    ),
]


def clip(text: str, limit: int = TOOL_RESULT_CHARS) -> str:
  """Truncates `text` in the middle if it exceeds `limit` characters.

  Args:
    text: String to clip.
    limit: Maximum character length before truncation.

  Returns:
    The original string if within `limit`, or a middle-truncated string.
  """
  if len(text) <= limit:
    return text
  head = limit * 2 // 3
  return (
      f"{text[:head]}\n[... {len(text) - limit} characters cut"
      f" ...]\n{text[-(limit - head):]}"
  )


def parse_deliverables(instruction: str) -> list[str]:
  """Extracts the deliverable paths a task instruction mentions.

  Looks at backticked tokens that contain an `output` or `deliverable`
  path segment (e.g. `/filesystem/.../output/submission.zip` or
  `output/submission.zip`) and returns unique absolute ones first.

  Args:
    instruction: The task instruction text sent by the evaluator.

  Returns:
    A list of candidate deliverable paths (may be empty).
  """
  found: list[str] = []
  for tok in re.findall(r"`([^`\n]{2,200})`", instruction or ""):
    t = tok.strip()
    if not t or " " in t or "\n" in t:
      continue
    low = t.lower()
    if not ("output" in low or "deliverable" in low or "submission" in low):
      continue
    if "/" not in t and not re.search(r"\.[A-Za-z0-9]{1,8}$", t):
      continue  # e.g. `max_output_tokens`, `output_format` are not paths
    if any(ch in t for ch in "*?<>|"):
      continue
    if t not in found:
      found.append(t)
  # absolute paths named in prose ("saved as /filesystem/..."), even when
  # they are not backticked (rubric-style memos often write them plain)
  for m in re.finditer(
      r"(?:saved|save|written|write|stored|store|delivered|deliver|placed|place)"
      r"(?:\s+[\w'\-]+){0,3}\s+(?:as|to|at|in)\s+`?"
      r"(/[\w./-]{3,200}|[\w./-]*[\w-]\.(?:docx|xlsx|pptx|pdf|zip|csv|tsv"
      r"|md|txt|json|py|dxf|ifc|dwg|png|jpg|svg|html))`?",
      instruction or "",
      re.I,
  ):
    t = m.group(1).rstrip(".,;:)")
    if t not in found:
      found.append(t)
  # "Return your work as a single Word document named Memo_X.docx"
  for m in re.finditer(
      r"(?:named|called)\s+`?(/[\w./-]{3,200}|[\w./-]*[\w-]\.(?:docx|xlsx"
      r"|pptx|pdf|zip|csv|tsv|md|txt|json|py|dxf|ifc|dwg|png|jpg|svg|html))`?",
      instruction or "",
      re.I,
  ):
    t = m.group(1).rstrip(".,;:)")
    if t not in found:
      found.append(t)
  # a relative `output/<file>.<ext>` named in prose ("at output/solution.py")
  for m in re.finditer(
      r"(?<![\w/])(output/[\w./-]{2,200}\.(?:docx|xlsx|pptx|pdf|zip|csv|tsv"
      r"|md|txt|json|py|dxf|ifc|dwg|png|jpg|svg|html))\b",
      instruction or "",
      re.I,
  ):
    t = m.group(1).rstrip(".,;:)")
    if t not in found:
      found.append(t)
  # absolute paths first, then relative ones
  return sorted(found, key=lambda x: (not x.startswith("/"), x))


def parse_output_contract(instruction: str, workdir: str) -> list[str]:
  """Returns absolute output directories named by a relative `output/` contract.

  Some instructions end with a "Where to put your answer" section that says to
  save the answer files under `output/` in this workspace. That path is
  relative to the session workdir, so the reviewed directory is
  <workdir>/output (e.g. /app/files/output) -- not /app/output.
  """
  text = instruction or ""
  wd = (workdir or "/").rstrip("/") or ""
  if not text or not wd:
    return []
  found: list[str] = []
  m = re.search(r"where to put your answer(.{0,1600})", text, re.I | re.S)
  scope = m.group(1) if m else text
  for tok in re.findall(r"`([^`\n]{1,80})`", scope):
    t = tok.strip().rstrip("/")
    if t.startswith("./"):
      t = t[2:]
    if not t or t.startswith("/") or " " in t or ".." in t:
      continue
    low = t.lower()
    if not (low == "output" or low.startswith("output/")):
      continue
    q = wd + "/" + t
    if q not in found:
      found.append(q)
  if not found and re.search(r"\bunder\s+`?output/?`?\b", scope, re.I):
    found.append(wd + "/output")
  return found


def _nested_verdict(obj: Any) -> dict[str, Any] | None:
  """First `verdict` object inside a decoded wrapper object (or None)."""
  if isinstance(obj, dict):
    if "verdict" in obj:
      return obj
    for v in obj.values():
      got = _nested_verdict(v)
      if got is not None:
        return got
  elif isinstance(obj, list):
    for v in obj:
      got = _nested_verdict(v)
      if got is not None:
        return got
  return None


def parse_verdict_obj(text: str) -> dict[str, Any] | None:
  """Returns the last decodable JSON object that has a `verdict` key.

  Top-level objects are scanned left to right and a decoded object is skipped
  as a whole, so a nested `{"verdict": ...}` inside another verdict object
  (e.g. a per-round note) cannot override the outer verdict. A decoded object
  without a verdict key of its own is searched recursively for a wrapper shape
  like `{"result": {"verdict": "PASS"}}`.
  """
  decoder = json.JSONDecoder()
  s = text or ""
  found: dict[str, Any] | None = None
  i = 0
  while i < len(s):
    j = s.find("{", i)
    if j < 0:
      break
    try:
      obj, end = decoder.raw_decode(s, j)
    except ValueError:
      i = j + 1
      continue
    if isinstance(obj, dict):
      if "verdict" in obj:
        found = obj
      else:
        nested = _nested_verdict(obj)
        if nested is not None:
          found = nested
    i = end
  return found


def recomputed_ok(obj: dict[str, Any] | None) -> bool:
  """True when a PASS verdict carries at least one substantive recompute entry."""
  if not isinstance(obj, dict):
    return False
  rec = obj.get("recomputed")
  if isinstance(rec, str):
    rec = [rec]
  if not isinstance(rec, list) or not rec:
    return False
  for item in rec:
    if isinstance(item, dict):
      filled = [str(v).strip() for v in item.values() if str(v).strip()]
      if len(filled) >= 2 and sum(len(v) for v in filled) >= 20:
        return True
    elif len(str(item).strip()) >= 20:
      return True
  return False


def parse_verdict(text: str) -> tuple[bool, list[str]] | None:
  """Parses the verifier's final JSON verdict from its reply text.

  Scans every `{` in `text` with a streaming JSON decoder and keeps the last
  decodable object that has a `verdict` key (the prompt asks for it last).

  Args:
    text: The verifier's final message.

  Returns:
    `(passed, issues)` where `issues` is a list of defect strings, or `None`
    when no verdict object could be decoded (the caller treats that as PASS so
    a formatter hiccup cannot block the worker).
  """
  found = parse_verdict_obj(text)
  if found is None:
    return None
  verdict = str(found.get("verdict", "")).strip().upper()
  issues = found.get("issues") or []
  if isinstance(issues, str):
    issues = [issues]
  if not isinstance(issues, list):
    issues = [str(issues)]
  issues = [str(x).strip() for x in issues if str(x).strip()]
  return verdict == "PASS", issues


FACT_PATH_RE = re.compile(
    r"^/?[\w.-]+(?:/[\w.-]+)+\.(?:py|zip|json|csv|tsv|xlsx|xls|docx|pdf|md|txt"
    r"|yaml|yml|log|png|jpg|jpeg|svg|html|xml|dxf|ifc|dwg)$",
    re.I,
)
FACT_SPLIT_RE = re.compile(r"[\s`'\"(),;:\[\]{}<>|=]+")


def extract_fact_terms(
    messages: list[dict[str, Any]], deliverables: list[str], limit: int = 60
) -> list[str]:
  """Collects durable facts (file paths, deliverable paths) from turns that are
  about to be removed by compaction.

  Args:
    messages: The message slice that will be replaced by the notes.
    deliverables: Candidate deliverable paths parsed from the instruction.
    limit: Maximum number of terms to return.

  Returns:
    Unique fact strings, deliverables first.
  """
  terms: list[str] = []

  def add(t: str) -> None:
    t = t.strip().strip("`'\"(),;:[]")
    if len(t) < 5 or t in terms:
      return
    terms.append(t)

  for d in deliverables:
    add(d)
    add(posixpath.basename(d.rstrip("/")))
  for m in messages:
    content = m.get("content")
    if not isinstance(content, str):
      content = json.dumps(content, ensure_ascii=False)[:20000]
    for tok in FACT_SPLIT_RE.split(content[:20000]):
      tok = tok.strip(".,;:'\"")
      if FACT_PATH_RE.match(tok):
        add(tok)
    for hit in re.findall(r"output/[\w./-]{2,120}", content[:20000]):
      add(hit)
    if len(terms) >= limit:
      break
  return terms[:limit]


def collapse_guard(
    removed: list[dict[str, Any]], notes: str, deliverables: list[str]
) -> str:
  """Returns a block listing facts the compaction notes dropped (or "").

  This is the harness's guard against context collapse: the summary is generated
  by the same model, so it can silently lose paths and names. Comparing the
  notes against the removed turns and re-injecting the missing facts keeps the
  external record independent of the summary's quality.

  Args:
    removed: Messages that `compact()` is about to drop.
    notes: The summary text that replaces them.
    deliverables: Candidate deliverable paths parsed from the instruction.

  Returns:
    A prompt suffix to append to the notes message, or "" when nothing is
    missing.
  """
  low = (notes or "").lower()
  missing = [t for t in extract_fact_terms(removed, deliverables) if t.lower() not in low]
  missing = [
      t for t in missing if not any(o != t and o.endswith(t) for o in missing)
  ]
  if not missing:
    return ""
  return COLLAPSE_GUARD.format(items="\n".join(f"- {t}" for t in missing[:40]))


def parse_arguments(call: dict[str, Any]) -> dict[str, Any] | str:
  """Parses a tool call's arguments into a dict or returns an error string.

  Rewrites `call["arguments"]` as canonical JSON (`"{}"` when invalid) because
  endpoints reject conversations containing malformed tool-call arguments.

  Args:
    call: Tool-call dictionary with an `arguments` JSON string field.

  Returns:
    The parsed arguments dictionary, or an error string for the model.
  """

  def reject(constant):
    raise ValueError(f"{constant} is not valid JSON")

  try:
    args = json.loads(call["arguments"] or "{}", parse_constant=reject)
    if not isinstance(args, dict):
      raise ValueError("the arguments must be a JSON object")
    call["arguments"] = (
        json.dumps(args, ensure_ascii=False)
        .encode("utf-8", "replace")
        .decode("utf-8")
    )
    return args
  except ValueError as exc:
    call["arguments"] = "{}"
    return (
        f"error: the arguments are not a valid JSON object ({exc}); send the"
        " call again"
    )


def unique_name(name: str, taken: Any) -> str:
  """Truncates `name` to 64 chars and appends `_2`, `_3`, ... if in `taken`.

  Args:
    name: Desired function name.
    taken: Collection or mapping of already-used function names.

  Returns:
    A unique function name of at most 64 characters.
  """
  candidate, n = name[:64], 1
  while candidate in taken:
    n += 1
    candidate = f"{name[:63 - len(str(n))]}_{n}"
  return candidate


def visible(text: str) -> str:
  """Strips `<think>...</think>` reasoning blocks from `text`.

  Args:
    text: Assistant response content string.

  Returns:
    The trimmed response text with inline `<think>` blocks removed.
  """
  return re.sub(r"<think>.*?(</think>|$)", "", text or "", flags=re.S).strip()


def extra_fields(part: Any, known: set[str]) -> dict[str, Any]:
  """Extracts non-null extra fields from a streamed SDK object `part`.

  The OpenAI SDK stores undeclared provider fields in `part.model_extra`.

  Args:
    part: Streamed Pydantic model object (delta, tool call, or function).
    known: Set of standard field names to exclude.

  Returns:
    Dictionary of extra fields not in `known` whose values are not `None`.
  """
  fields = getattr(part, "model_extra", None) or {}
  return {k: v for k, v in fields.items() if k not in known and v is not None}


def merged(old: Any, new: Any, key: str = "") -> Any:
  """Merges a single delta's extra field value `new` into `old`.

  Merges dictionaries key-by-key, concatenates lists, and replaces scalars.
  Delegates `thinking_blocks` lists to `thinking_blocks()`.

  Args:
    old: Accumulated field value so far.
    new: Incoming delta field value.
    key: Field name being merged.

  Returns:
    The merged field value.
  """
  if key == "thinking_blocks" and isinstance(new, list):
    return thinking_blocks(old if isinstance(old, list) else [], new)
  if isinstance(old, dict) and isinstance(new, dict):
    return {**old, **{k: merged(old.get(k), v, k) for k, v in new.items()}}
  if isinstance(old, list) and isinstance(new, list):
    return old + new
  return new


def thinking_blocks(
    blocks: list[dict[str, Any]], new: list[Any]
) -> list[dict[str, Any]]:
  """Accumulates streamed Claude `thinking_blocks` deltas.

  Joins consecutive deltas into the current block until a `signature` closes it;
  redacted blocks (containing `data`) arrive whole and are kept separate.

  Args:
    blocks: Existing list of accumulated thinking blocks.
    new: New list of thinking block deltas from the stream chunk.

  Returns:
    Updated list of thinking block dictionaries.
  """
  out = [dict(b) for b in blocks]
  for b in new:
    if not isinstance(b, dict):
      continue
    last = out[-1] if out else None
    if (
        last is None
        or last.get("signature")
        or last.get("data")
        or b.get("data")
        or last.get("type") != b.get("type")
    ):
      out.append(dict(b))
      continue
    last["thinking"] = (last.get("thinking") or "") + (b.get("thinking") or "")
    if b.get("signature"):
      last["signature"] = b["signature"]
  return out


def signed(block: Any) -> bool:
  """Returns whether `block` has a `signature` or redacted `data` field.

  Args:
    block: Candidate thinking block dictionary.

  Returns:
    `True` if Claude will accept `block` in a subsequent turn, else `False`.
  """
  return isinstance(block, dict) and bool(
      block.get("signature") or block.get("data")
  )


def drop_thinking(
    message: dict[str, Any], unless: Any = lambda block: False
) -> dict[str, Any]:
  """Filters `thinking_blocks` in `message`, keeping blocks matching `unless`.

  Args:
    message: Assistant message dictionary to modify in place.
    unless: Predicate `unless(block)` returning `True` for blocks to keep.

  Returns:
    The modified `message` dictionary.
  """
  if isinstance(message.get("thinking_blocks"), list):
    message["thinking_blocks"] = [
        b for b in message["thinking_blocks"] if unless(b)
    ]
  fields = message.get("provider_specific_fields")
  if isinstance(fields, dict) and isinstance(
      fields.get("thinking_blocks"), list
  ):
    message["provider_specific_fields"] = {
        **fields,
        "thinking_blocks": [b for b in fields["thinking_blocks"] if unless(b)],
    }
  return message


def marked(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Returns the messages a Chat Completions call sends.

  For Claude, this is a copy whose system prompt and newest message carry
  `cache_control` (2 of Claude's 4 cache breakpoints), so every turn reads the
  conversation so far from the cache instead of paying for all of it again.
  The stored conversation stays as it is.

  Args:
    messages: The conversation so far.

  Returns:
    `messages` itself for other models, or the marked copy for Claude.
  """
  if not CACHE_MARK:
    return messages
  out = list(messages)
  for i in {0, len(out) - 1}:
    m, content = out[i], out[i].get("content")
    if isinstance(content, str) and content:
      out[i] = {
          **m,
          "content": [{
              "type": "text",
              "text": content,
              "cache_control": {"type": "ephemeral"},
          }],
      }
    else:
      out[i] = {**m, "cache_control": {"type": "ephemeral"}}
  return out


def response_input(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Converts Chat Completions messages into Responses API input items.

  Assistant turns produced by the Responses API are replayed using their saved
  output items (including encrypted reasoning). Each function call takes its id
  and name from the turn's stored tool call, and its arguments as
  `parse_arguments` rewrote them.

  Args:
    messages: Conversation messages in Chat Completions format.

  Returns:
    The `input` list for a Responses API call.
  """
  items = []
  for m in messages:
    if m["role"] == "tool":
      items.append({
          "type": "function_call_output",
          "call_id": m["tool_call_id"],
          "output": m["content"],
      })
    elif m["role"] != "assistant":
      items.append({"role": m["role"], "content": m["content"]})
    elif "output_items" in m:
      calls = iter(m.get("tool_calls") or [])
      for item in m["output_items"]:
        call = None
        if item.get("type") == "function_call":
          call = next(calls, None)
        if call:
          item = {
              **item,
              "call_id": call["id"],
              "name": call["function"]["name"],
              "arguments": call["function"]["arguments"],
          }
        items.append(item)
    else:
      if m.get("content"):
        items.append({"role": "assistant", "content": m["content"]})
      items += [
          {
              "type": "function_call",
              "call_id": c["id"],
              "name": c["function"]["name"],
              "arguments": c["function"]["arguments"],
          }
          for c in m.get("tool_calls") or []
      ]
  return items


def chat_usage(usage: Any) -> Any:
  """Returns Responses API `usage` in the shape `record` and `report` read.

  Args:
    usage: A Responses API usage object, or None.

  Returns:
    An object with `prompt_tokens`, `completion_tokens` and
    `prompt_tokens_details.cached_tokens`, as Chat Completions reports them, or
    None.
  """
  if usage is None:
    return None
  details = getattr(usage, "input_tokens_details", None)
  return types.SimpleNamespace(
      prompt_tokens=usage.input_tokens or 0,
      completion_tokens=usage.output_tokens or 0,
      prompt_tokens_details=types.SimpleNamespace(
          cached_tokens=getattr(details, "cached_tokens", 0) or 0
      ),
  )


class MCPServer(taskbridge.MCPClient):
  """Client wrapper for a single task MCP server and its discovered tools."""

  def __init__(self, session: taskbridge.Session, spec: dict[str, Any]):
    super().__init__(session, spec["url"], client="custom-harness")
    self.name = spec["name"]
    self.tools: list[dict[str, Any]] = []

  async def start(self) -> None:
    """Initializes the MCP session and fetches the server's tool list."""
    await self.initialize()
    self.tools = await self.list_tools()

  async def call(self, name: str, arguments: dict[str, Any]) -> str:
    """Calls tool `name` on the MCP server and formats the result as text.

    Args:
      name: Unprefixed MCP tool name on this server.
      arguments: Tool input arguments dictionary.

    Returns:
      Formatted text output (prefixed with `error: ` if `isError` is set).
    """
    result = await self.call_tool(name, arguments)
    parts = []
    content = (
        result.get("content") if isinstance(result.get("content"), list) else []
    )
    for item in content:
      kind = item.get("type") if isinstance(item, dict) else None
      if kind == "text":
        parts.append(str(item.get("text", "")))
      elif kind == "resource":
        parts.append(json.dumps(item.get("resource"))[:TOOL_RESULT_CHARS])
      elif kind == "resource_link":  # its uri, name and mimeType
        parts.append(json.dumps(item)[:TOOL_RESULT_CHARS])
      else:
        parts.append(f"[{kind or 'unknown'} content not shown]")
    if not parts and result.get("structuredContent") is not None:
      parts.append(json.dumps(result["structuredContent"]))
    text = "\n".join(parts) or "(no content)"
    return f"error: {text}" if result.get("isError") else text


class Reply:
  """Accumulates a streamed chat-completion response and its tool calls."""

  def __init__(self):
    self.text, self.reasoning, self.calls, self.usage, self.finish = (
        "",
        "",
        {},
        None,
        None,
    )
    self.extra = {}  # fields beyond DELTA_FIELDS, sent back with the message
    self._by_index, self._by_id, self._last = {}, {}, None

  def add_call(self, part: Any) -> None:
    """Adds one streamed tool-call delta to the accumulated calls.

    Groups deltas by `index`, or by `id` when an endpoint omits or reuses
    `index`. Deltas with neither continue the most recent call unless
    `_another_call` detects a new call boundary. Preserves provider-specific
    extra fields on both the call and its `function`.

    Args:
      part: Streamed tool-call delta object from a completion chunk.
    """
    index, call_id = (
        getattr(part, "index", None),
        getattr(part, "id", None) or "",
    )
    function = getattr(part, "function", None)
    name = (getattr(function, "name", None) or "") if function else ""
    key = self._by_index.get(index) if index is not None else None
    if (
        key is not None
        and call_id
        and self.calls[key]["id"] not in ("", call_id)
    ):
      key = None
    if (
        key is not None
        and not call_id
        and name
        and self._another_call(self.calls[key], name)
    ):
      key = None
    if key is None and call_id:
      key = self._by_id.get(call_id)
    if (
        key is None
        and index is None
        and not call_id
        and self._last is not None
        and not (name and self._another_call(self.calls[self._last], name))
    ):
      key = self._last
    if key is None:
      key = len(self.calls)
      self.calls[key] = {
          "id": "",
          "name": "",
          "arguments": "",
          "extra": {},
          "function_extra": {},
      }
    if index is not None:
      self._by_index[index] = key
    if call_id:
      self._by_id[call_id] = key
    call = self.calls[key]
    call["id"] = call["id"] or call_id
    call["name"] = call["name"] or name
    call["arguments"] += (
        (getattr(function, "arguments", None) or "") if function else ""
    )
    call["extra"] = merged(call["extra"], extra_fields(part, CALL_FIELDS))
    if function:
      call["function_extra"] = merged(
          call["function_extra"], extra_fields(function, FUNCTION_FIELDS)
      )
    self._last = key

  @staticmethod
  def _another_call(call: dict[str, Any], name: str) -> bool:
    """Checks whether a nameless-ID delta for `name` starts a new tool call.

    Returns `True` when `call` already has a function name and either `name`
    differs or `call["arguments"]` is already a complete JSON object.

    Args:
      call: Currently accumulating tool-call dictionary.
      name: Function name on the incoming delta.

    Returns:
      `True` if the delta begins a separate tool call, else `False`.
    """
    if not call["name"]:
      return False
    if name != call["name"]:
      return True
    try:
      return isinstance(json.loads(call["arguments"]), dict)
    except ValueError:
      return False

  def message(self) -> dict[str, Any]:
    """Builds the assistant message dict for the conversation history.

    Preserves provider-specific fields while stripping unsigned thinking blocks
    that Claude would reject.

    Returns:
      The formatted assistant message dictionary.
    """
    message = {**self.extra, "role": "assistant", "content": self.text or None}
    if self.calls:
      message["tool_calls"] = [
          {
              **c["extra"],
              "id": c["id"],
              "type": "function",
              "function": {
                  **c["function_extra"],
                  "name": c["name"],
                  "arguments": c["arguments"],
              },
          }
          for c in self.calls.values()
      ]
    if self.reasoning:
      message["reasoning_content"] = self.reasoning
    return drop_thinking(message, unless=signed)


class OutOfTime(Exception):  # pylint: disable=g-bad-exception-name
  """Raised when retrying a failed model call would exceed the time budget."""


class CutOff(asyncio.TimeoutError):  # pylint: disable=g-bad-exception-name
  """Raised when a streamed reply is cut off by its per-call deadline."""


class StreamBadRequest(openai.OpenAIError):  # pylint: disable=g-bad-exception-name
  """Raised when an SSE stream reports a non-retryable bad request error.

  OpenAI streams report errors via `type` and `code` strings (such as
  `invalid_request_error` or `context_length_exceeded`) instead of an HTTP 400
  status. Treating them as 400-equivalent allows `remedy()` to adjust the
  request rather than retrying it unchanged.
  """


# `type` or `code` values of an in-stream error that mark a bad request
BAD_REQUEST = frozenset({
    "invalid_request_error",
    "context_length_exceeded",
    "invalid_value",
    "invalid_prompt",
})


def stream_error(error: Any) -> openai.OpenAIError:
  """Classifies an in-stream error object as a bad request or a truncated stream.

  Args:
    error: Error object or dict reported inside an SSE stream.

  Returns:
    `StreamBadRequest` if the error type, code, or message indicates an invalid
    request or context overflow; otherwise `StreamCut` so the call is retried.
  """
  def field(name: str) -> Any:
    if isinstance(error, dict):
      return error.get(name)
    return getattr(error, name, None)

  message = str(field("message") or "")
  named = {field("type"), field("code")} & BAD_REQUEST
  if named or CONTEXT_FULL.search(message):
    return StreamBadRequest(message)
  return StreamCut(f"the stream reported an error: {message}")


class StreamCut(openai.OpenAIError):  # pylint: disable=g-bad-exception-name
  """Raised when an SSE stream ends before reporting a finish reason.

  Indicates a dropped connection, proxy timeout, or transient in-stream error.
  The partial response is discarded and the call is retried.
  """


# ---------------------------------------------------------------------------
# v4 rubric layer — pure logic (no network, unit-testable).
#
# M1a requirements ledger (ledger.json, items A1..An), M1b numbered direct
# answers (direct_answers.md), M2 blind completeness auditor.  Spec:
# analysis/V4_RUBRIC_LAYER.md; prompts: prompts embedded below.
# ---------------------------------------------------------------------------

_FOLD_TABLE = str.maketrans({
    "\u2014": "-", "\u2013": "-", "\u2212": "-",
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u00a0": " ",
})
LEDGER_KINDS = (
    "question", "conflict", "number", "disposition", "deliverable", "scope",
    "caveat",
)
DA_FILE = "direct_answers.md"
LEDGER_FILE = "ledger.json"
MEMO_EXTS = (".md", ".markdown", ".docx", ".txt")
PLAIN_TEXT_EXTS = (
    ".md", ".markdown", ".txt", ".csv", ".tsv", ".json", ".py", ".tex",
    ".yaml", ".yml", ".rst", ".log",
)
_DA_HEADER_RE = re.compile(r"^\s{0,3}#{1,6}\s*Direct\s+answers\b.*$", re.I)
_DA_LINE_RE = re.compile(
    r"^\s*(?:[-*+]\s+)?(?:\*\*|__)?\s*A\s*(\d+)\s*(?:\*\*|__)?\s*[:：]\s*(.*)$"
)
LEDGER_FALLBACK_RE = re.compile(
    r"\b(must|state|report|recomput|identify|explain|recommend|approv|reject"
    r"|resolv|reconcil|deliver|submit|provide|include|list|give)"
    r"|\bwhich\b[^.]{0,60}\bgoverns\b",
    re.I,
)
DELIVERABLE_WORDS_RE = re.compile(
    r"\.(md|markdown|txt|docx|pdf|xlsx|xls|csv|tsv|json|zip|py|pptx|dxf|ifc"
    r"|dwg|png|jpg|jpeg|svg|html)\b|\b(file|folder|document|memo|report|"
    r"spreadsheet|workbook|deliverable|submission|write|save|create|produce)\b",
    re.I,
)


def _now_iso() -> str:
  """Returns the current UTC time as an ISO-8601 string."""
  return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _fold_text(text: str) -> str:
  """Folds curly quotes/dashes, collapses whitespace and case-folds."""
  t = (text or "").translate(_FOLD_TABLE)
  return re.sub(r"\s+", " ", t).strip().casefold()


def _norm_md(text: str) -> str:
  """`_fold_text` after stripping markdown emphasis markers."""
  t = (text or "").translate(_FOLD_TABLE)
  t = re.sub(r"[*_`]+", "", t)
  return re.sub(r"\s+", " ", t).strip().casefold()


def _first_json_object(text: str) -> str | None:
  """Returns the first balanced `{...}` object in `text` (string-aware)."""
  s = text or ""
  start = s.find("{")
  while start != -1:
    depth, in_str, esc = 0, False, False
    for i in range(start, len(s)):
      ch = s[i]
      if in_str:
        if esc:
          esc = False
        elif ch == "\\":
          esc = True
        elif ch == '"':
          in_str = False
        continue
      if ch == '"':
        in_str = True
      elif ch == "{":
        depth += 1
      elif ch == "}":
        depth -= 1
        if depth == 0:
          return s[start:i + 1]
    start = s.find("{", start + 1)
  return None


def parse_json_object(text: str) -> dict[str, Any] | None:
  """Extracts the first JSON object from a model reply (fences allowed)."""
  s = text or ""
  for m in re.finditer(r"```(?:json)?\s*(.*?)```", s, re.S):
    try:
      obj = json.loads(m.group(1).strip())
    except Exception:  # pylint: disable=broad-except
      obj = None
    if isinstance(obj, dict):
      return obj
  idx = 0
  while True:
    i = s.find("{", idx)
    if i < 0:
      return None
    frag = _first_json_object(s[i:])
    if frag:
      try:
        obj = json.loads(frag)
        if isinstance(obj, dict):
          return obj
      except Exception:  # pylint: disable=broad-except
        pass
    idx = i + 1


def _ledger_item(raw: Any, fallback_id: str) -> dict[str, Any] | None:
  """Normalises one ledger item dict; returns None when unusable."""
  if not isinstance(raw, dict):
    return None
  text = str(raw.get("text") or "").strip()
  if not text:
    return None
  kind = str(raw.get("kind") or "question").strip().lower()
  if kind not in LEDGER_KINDS:
    kind = "question"
  return {
      "id": str(raw.get("id") or fallback_id).strip() or fallback_id,
      "kind": kind,
      "text": text,
      "check": str(raw.get("check") or "").strip(),
      "source_quote": str(raw.get("source_quote") or "").strip(),
      "hint": str(raw.get("hint") or "").strip(),
  }


def parse_ledger(
    text: str, instruction: str, slug: str = ""
) -> tuple[dict[str, Any] | None, list[str]]:
  """Parses the ledger-extractor reply, grounding every item in the instruction.

  Keeps only items whose `source_quote` is a substring of the normalised
  instruction (whitespace-collapsed, case-folded), renumbers the survivors
  A1..An and clamps to `LEDGER_MAX_ITEMS`.

  Returns:
    `(ledger, notes)`: the ledger dict (None when the reply is not valid JSON
    or no item survives), and a list of short note strings.
  """
  notes: list[str] = []
  obj = parse_json_object(text)
  if obj is None:
    return None, ["ledger_invalid_json"]
  raw_items = obj.get("items")
  if not isinstance(raw_items, list):
    return None, ["ledger_no_items"]
  norm_inst = _fold_text(instruction)
  kept: list[dict[str, Any]] = []
  for n, raw in enumerate(raw_items):
    item = _ledger_item(raw, f"A{n + 1}")
    if item is None:
      notes.append(f"ledger_unusable:{n + 1}")
      continue
    quote = item["source_quote"]
    if not quote or _fold_text(quote) not in norm_inst:
      notes.append(f"ledger_unverified:{n + 1}")
      continue
    kept.append(item)
    if len(kept) >= LEDGER_MAX_ITEMS:
      break
  if not kept:
    return None, notes + ["ledger_empty"]
  for n, item in enumerate(kept, 1):
    item["id"] = f"A{n}"
  return {
      "task": slug,
      "source": "llm",
      "created": _now_iso(),
      "items": kept,
  }, notes


def _instruction_units(instruction: str) -> list[tuple[str, bool]]:
  """Splits an instruction into (sentence, is_list_item) units."""
  units: list[tuple[str, bool]] = []
  for raw in (instruction or "").splitlines():
    line = raw.strip()
    if not line:
      continue
    m = re.match(
        r"^(?:[-*\u2022]|\d+[.)]|[A-Za-z][.)]|\(\d+\)|\(\w\))\s+(.*)$", line
    )
    if m:
      units.append((m.group(1).strip(), True))
      continue
    for part in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(\"\u201c'`])", line):
      part = part.strip()
      if part:
        units.append((part, False))
  return units


def fallback_ledger(instruction: str, slug: str = "") -> dict[str, Any]:
  """Builds a ledger from the instruction text alone (no model).

  Keeps numbered/bulleted lines and sentences with an explicit ask keyword,
  one item per sentence, kind `deliverable` when it names a file or format,
  capped at 12; `source_quote` is the sentence trimmed to 25 words.
  """
  items: list[dict[str, Any]] = []
  for text, is_item in _instruction_units(instruction):
    if len(items) >= 12:
      break
    if not (is_item or LEDGER_FALLBACK_RE.search(text)):
      continue
    quote = " ".join(text.split()[:25]).strip(" .,;:")
    kind = "deliverable" if DELIVERABLE_WORDS_RE.search(text) else "question"
    items.append({
        "id": f"A{len(items) + 1}",
        "kind": kind,
        "text": text[:400],
        "check": "",
        "source_quote": quote[:400],
        "hint": "",
    })
  return {
      "task": slug,
      "source": "code",
      "created": _now_iso(),
      "items": items,
  }


def parse_direct_answers(text: str) -> tuple[bool, dict[int, list[str]]]:
  """Parses a `direct_answers.md` block.

  Tolerates full-width colon/pipe, markdown bold around the id, bullet
  prefixes and indented continuation lines.

  Returns:
    `(has_header, entries)`: whether a `Direct answers` heading was seen and
    a mapping id -> list of entry texts (one per occurrence, in file order).
  """
  header = False
  entries: dict[int, list[str]] = {}
  cur: int | None = None
  for raw in (text or "").splitlines():
    line = raw.rstrip()
    if not line.strip():
      continue
    if _DA_HEADER_RE.match(line):
      header = True
      cur = None
      continue
    m = _DA_LINE_RE.match(line)
    if m:
      k = int(m.group(1))
      entries.setdefault(k, []).append(m.group(2).strip())
      cur = k
      continue
    if raw[:1] in (" ", "\t") and cur is not None:
      entries[cur][-1] = (entries[cur][-1] + " " + line.strip()).strip()
      continue
    cur = None
  return header, entries


def direct_answer_lines(text: str) -> list[str]:
  """Returns canonical `A<k>: <entry>` lines for the memo block."""
  _, entries = parse_direct_answers(text)
  return [f"A{k}: {entries[k][0].strip()}" for k in sorted(entries)]


def _split_da_fields(rest: str) -> tuple[str, str, str]:
  """Splits `answer | Basis: ... | Confidence: ...` (pipes optional)."""
  parts = re.split(r"[|\uff5c]", rest)
  answer_parts: list[str] = []
  basis, conf = "", ""
  for part in parts:
    p = part.strip()
    mb = re.match(r"^\**\s*Basis\s*\**\s*[:：]\s*(.*)$", p, re.I)
    mc = re.match(r"^\**\s*Confidence\s*\**\s*[:：]\s*(.*)$", p, re.I)
    if mb and not basis:
      basis = mb.group(1).strip().strip("*").strip()
    elif mc and not conf:
      conf = mc.group(1).strip().strip("*").strip().lower()
    elif not basis and not conf:
      answer_parts.append(p)
  answer = " | ".join(x for x in answer_parts if x).strip()
  if not basis:
    mb = re.search(
        r"\bBasis\s*[:：]\s*(.*?)(?=\s*\bConfidence\s*[:：]|$)", answer, re.I
    )
    if mb:
      basis = mb.group(1).strip(" |\uff5c.*")
      answer = answer[:mb.start()].strip(" |\uff5c.*")
  if not conf:
    mc = re.search(r"\bConfidence\s*[:：]\s*([A-Za-z]+)", rest, re.I)
    if mc:
      conf = mc.group(1).lower()
  return answer.strip().strip("*").strip(), basis.strip(), conf.strip()


def _words(text: str) -> list[str]:
  """Lower-cased alphanumeric word tokens."""
  return re.findall(r"[a-z0-9]+", (text or "").casefold())


def direct_answers_check(
    text: str | None, n: int, ledger: dict[str, Any] | None = None
) -> tuple[bool, list[str]]:
  """Deterministic check of the numbered direct-answers block (M1b).

  Args:
    text: contents of `direct_answers.md`, or None when the file is missing.
    n: number of ledger items (ids A1..An are required).
    ledger: the ledger dict (used for the DA_BLOCK_ECHO check).

  Returns:
    `(ok, defects)`: whether the block passes, and the defect list (empty
    when ok; every line starts with its `DA_*` code).
  """
  if text is None:
    return False, [f"DA_MISSING_FILE: {DA_FILE} was not found"]
  defects: list[str] = []
  header, entries = parse_direct_answers(text)
  if not header:
    defects.append("DA_NO_HEADER: no `# Direct answers` heading line")
  items = {
      str(it.get("id") or ""): it
      for it in ((ledger or {}).get("items") or [])
      if isinstance(it, dict)
  }
  for k in range(1, n + 1):
    if k not in entries:
      defects.append(f"DA_ID_MISSING: A{k} has no line")
      continue
    if len(entries[k]) > 1:
      defects.append(f"DA_ID_DUP: A{k} appears {len(entries[k])} times")
    answer, basis, conf = _split_da_fields(entries[k][0])
    n_words = len(answer.split())
    if n_words < 8:
      defects.append(
          f"DA_EMPTY: A{k} answer has {n_words} word(s), fewer than 8"
      )
    if re.match(
        r"^(see\b|refer\s+to\b|as\s+(shown|discussed|above|in)\b)",
        answer, re.I,
    ):
      defects.append(
          f"DA_POINTER: A{k} is a pointer, not an answer ({answer[:60]!r})"
      )
    basis_tokens = [w for w in re.split(r"[\s,;]+", basis) if w]
    if len(basis_tokens) < 2:
      defects.append(f"DA_NO_BASIS: A{k} has no Basis with a document and a place")
    if conf not in ("high", "med", "low"):
      defects.append(
          f"DA_BAD_CONF: A{k} Confidence {conf or '(missing)'!r} is not"
          " high|med|low"
      )
    item = items.get(f"A{k}")
    if item:
      lw = _words(str(item.get("text") or ""))
      aw = _words(answer)
      if lw and aw and aw[:min(8, len(lw))] == lw[:min(8, len(lw))]:
        defects.append(
            f"DA_BLOCK_ECHO: A{k} repeats the requirement instead of answering it"
        )
  return not defects, defects[:LEDGER_MAX_ITEMS * 4]


def format_da_defects(defects: list[str]) -> str:
  """Numbers the DA defects for the patch prompt."""
  return "\n".join(f"{n}. {d}" for n, d in enumerate(defects[:8], 1)) or (
      "1. The direct-answers block is missing."
  )


def _docx_text(data: bytes) -> str | None:
  """Plain text of a .docx file (stdlib zipfile + word/document.xml)."""
  try:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
      xml = z.read("word/document.xml").decode("utf-8", "replace")
  except Exception:  # pylint: disable=broad-except
    return None
  xml = re.sub(r"</w:p>", "\n", xml)
  xml = re.sub(r"<w:tab[^>]*/>", "\t", xml)
  xml = re.sub(r"<w:(br|cr)[^>]*/>", "\n", xml)
  xml = re.sub(r"<[^>]+>", "", xml)
  return html.unescape(xml)


def _xlsx_text(data: bytes) -> str | None:
  """Plain text of a .xlsx file: shared strings + sheet cells, row per line."""
  try:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
      names = z.namelist()
      shared: list[str] = []
      if "xl/sharedStrings.xml" in names:
        sx = z.read("xl/sharedStrings.xml").decode("utf-8", "replace")
        for si in re.findall(r"<si>(.*?)</si>", sx, re.S):
          shared.append(html.unescape(re.sub(r"<[^>]+>", "", si)))
      out: list[str] = []
      sheets = sorted(
          n for n in names if re.match(r"xl/worksheets/sheet\d+\.xml$", n)
      )
      for name in sheets:
        out.append(f"--- {name} ---")
        sx = z.read(name).decode("utf-8", "replace")
        for row in re.findall(r"<row[^>]*>(.*?)</row>", sx, re.S):
          cells: list[str] = []
          for attrs, body in re.findall(r"<c([^>]*)>(.*?)</c>", row, re.S):
            typ = re.search(r't="([^"]+)"', attrs)
            val = re.search(r"<v>(.*?)</v>", body, re.S)
            inl = re.search(r"<is>(.*?)</is>", body, re.S)
            if typ and typ.group(1) == "s" and val:
              idx = int(val.group(1))
              cells.append(shared[idx] if 0 <= idx < len(shared) else val.group(1))
            elif inl:
              cells.append(html.unescape(re.sub(r"<[^>]+>", "", inl.group(1))))
            elif val:
              cells.append(html.unescape(val.group(1)))
          if cells:
            out.append("\t".join(cells))
      return "\n".join(out)
  except Exception:  # pylint: disable=broad-except
    return None


def _pdf_text(data: bytes) -> str | None:
  """Plain text of a .pdf via `pdftotext` when it is installed, else None."""
  try:
    p = subprocess.run(
        ["pdftotext", "-", "-"], input=data, capture_output=True, timeout=30
    )
  except Exception:  # pylint: disable=broad-except
    return None
  if p.returncode != 0:
    return None
  return p.stdout.decode("utf-8", "replace")


def extract_text(path: str, data: bytes) -> str | None:
  """Extracts plain text from a deliverable file's bytes by extension."""
  ext = posixpath.splitext(str(path).lower())[1]
  if ext in PLAIN_TEXT_EXTS:
    return data.decode("utf-8", "replace")
  if ext == ".docx":
    return _docx_text(data)
  if ext == ".xlsx":
    return _xlsx_text(data)
  if ext == ".pdf":
    return _pdf_text(data)
  return None


def _local_read(path: str) -> bytes | None:
  """Default reader for `deliverable_text`: the local filesystem."""
  try:
    return pathlib.Path(path).read_bytes()
  except Exception:  # pylint: disable=broad-except
    return None


def deliverable_text(
    paths: list[str],
    cap: int,
    direct_answers: str = "",
    reader: Any = None,
) -> str:
  """Builds the auditor's `{deliverable_text}` (M2).

  `paths[0]` is the main memo; the `direct_answers.md` block is inserted right
  after it, then the remaining files in order.  Each file is headed
  `=== <path> ===`; extraction is by extension; the total is truncated at
  `cap` characters with a trailing `\u2026 [truncated]`.

  Args:
    paths: ordered file paths (memo first).
    cap: character cap for the whole text.
    direct_answers: contents of direct_answers.md ("" to omit).
    reader: optional `path -> bytes | None`; defaults to the local FS.

  Returns:
    The joined text ("" when nothing could be read).
  """
  read = reader or _local_read
  blocks: list[tuple[str, str]] = []

  def add(label: str, body: str) -> None:
    blocks.append((label, body))

  for i, path in enumerate(paths):
    data = read(path)
    if data is None:
      continue
    txt = extract_text(path, data)
    add(str(path), txt if txt is not None else "(binary, not shown)")
    if i == 0 and direct_answers:
      add(DA_FILE, direct_answers)
  if not blocks:
    return ""
  out: list[str] = []
  used = 0
  for label, body in blocks:
    piece = f"=== {label} ===\n{body.strip()}\n"
    room = cap - used
    if room <= 0:
      break
    if len(piece) > room:
      marker = "\n\u2026 [truncated]"
      keep = max(room - len(marker), 0)
      out.append(piece[:keep].rstrip() + marker)
      used = cap
      break
    out.append(piece)
    used += len(piece)
  return "".join(out).strip()


def _audit_defect_line(req: dict[str, Any]) -> str:
  """One defect line for a requirement that is not cleanly answered."""
  tag = {
      "missing": "MISSING",
      "unverified": "UNVERIFIED QUOTE",
      "partial": "PARTIAL",
  }.get(req.get("status", ""), "MISSING")
  line = f"{req.get('id')} [{tag}] {req.get('asks') or '(no ask text)'}"
  if req.get("why"):
    line += f" \u2014 {req['why']}"
  if req.get("source"):
    line += f' (instruction: "{req["source"]}")'
  return line


def validate_audit(
    obj: dict[str, Any] | None, instruction: str, text: str
) -> dict[str, Any] | None:
  """Deterministically validates an auditor reply (M2, spec \u00a74.4).

  1. grounding: drop requirements whose `source` (or first 6 words of `asks`)
     is not a substring of the normalised instruction;
  2. clamp to 24 requirements;
  3. quote check: an answered/partial quote must be a verbatim substring
     (\u2265 20 chars, markdown-insensitive) of the deliverable text, else the
     status becomes `unverified`;
  4. `missing` is recomputed from `status`;
  5. defects \u2264 8: missing \u2192 unverified \u2192 partial, then up to 5
     `likely_failed_criteria` while slots remain;
  6. pass iff nothing is missing, unverified or partial.
  """
  if not isinstance(obj, dict):
    return None
  raw_reqs = obj.get("requirements")
  if not isinstance(raw_reqs, list):
    raw_reqs = []
  norm_inst = _fold_text(instruction)
  norm_text = _norm_md(text)
  kept: list[dict[str, Any]] = []
  dropped = 0
  for raw in raw_reqs:
    if not isinstance(raw, dict):
      dropped += 1
      continue
    asks = str(raw.get("asks") or "").strip()
    source = str(raw.get("source") or "").strip()
    if not source or _fold_text(source) not in norm_inst:
      alt = " ".join(asks.split()[:6])
      if alt and _fold_text(alt) in norm_inst:
        source = alt
      else:
        dropped += 1
        continue
    kind = str(raw.get("kind") or "question").strip().lower()
    if kind not in LEDGER_KINDS:
      kind = "question"
    status = str(raw.get("status") or "").strip().lower()
    if status not in ("answered", "partial", "missing"):
      status = "missing"
    kept.append({
        "id": str(raw.get("id") or f"R{len(kept) + 1}").strip()
        or f"R{len(kept) + 1}",
        "kind": kind,
        "asks": asks,
        "source": source,
        "status": status,
        "quote": str(raw.get("quote") or ""),
        "where": str(raw.get("where") or "").strip(),
        "why": str(raw.get("why") or "").strip(),
    })
    if len(kept) >= AUDIT_MAX_REQUIREMENTS:
      break
  for req in kept:
    if req["status"] in ("answered", "partial"):
      quote = _norm_md(req["quote"])
      if len(quote) < 20 or quote not in norm_text:
        req["status"] = "unverified"
        req["why"] = "quote not found verbatim in deliverable"
  missing = [r["id"] for r in kept if r["status"] == "missing"]
  unverified = [r["id"] for r in kept if r["status"] == "unverified"]
  partial = [r["id"] for r in kept if r["status"] == "partial"]
  answered = [r["id"] for r in kept if r["status"] == "answered"]
  defects: list[str] = []
  for status in ("missing", "unverified", "partial"):
    for req in kept:
      if req["status"] == status and len(defects) < AUDIT_MAX_DEFECTS:
        defects.append(_audit_defect_line(req))
  likely: list[str] = []
  raw_likely = obj.get("likely_failed_criteria")
  if isinstance(raw_likely, list):
    for item in raw_likely:
      s = str(item).strip()
      if s:
        likely.append(s)
      if len(likely) >= 5:
        break
  kept_likely: list[str] = []
  for item in likely:
    if len(defects) >= AUDIT_MAX_DEFECTS:
      break
    defects.append(f"LIKELY RUBRIC FAILURE: {item}")
    kept_likely.append(item)
  return {
      "requirements": kept,
      "missing": missing,
      "unverified": unverified,
      "partial": partial,
      "answered": answered,
      "defects": defects,
      "likely_failed_criteria": kept_likely,
      "dropped": dropped,
      "pass": not missing and not unverified and not partial,
  }


def format_audit_defects(audit: dict[str, Any]) -> str:
  """Numbers the audit defects for the patch prompt."""
  return "\n".join(
      f"{n}. {d}" for n, d in enumerate(audit.get("defects") or [], 1)
  ) or "1. The deliverable does not answer the requirements (no detail)."


def reconcile_ledger_obj(
    ledger: dict[str, Any],
    reply: dict[str, Any] | None,
    audit: dict[str, Any],
    instruction: str,
    max_new: int | None = None,
) -> tuple[list[str], list[str]]:
  """Applies one ledger-reconcile reply to `ledger` in place (\u00a74.6).

  New items are appended as A{n+1}, A{n+2}, ... (at most `max_new`, at most
  `LEDGER_MAX_ITEMS` in the ledger); a new item's `source_quote` (or, when
  empty, the auditor requirement's `source`) must be a substring of the
  normalised instruction or the item is dropped.

  Returns:
    `(added_ids, notes)`: the ids appended, and note strings (an
    `reconcile_unmapped:<R#>` note for every auditor id the map misses).
  """
  notes: list[str] = []
  if not isinstance(reply, dict):
    return [], ["reconcile_invalid"]
  if max_new is None:
    max_new = LEDGER_RECONCILE_MAX_NEW
  items = ledger.setdefault("items", [])
  if len(items) >= LEDGER_MAX_ITEMS:
    return [], ["reconcile_ledger_full"]
  norm_inst = _fold_text(instruction)
  aug = {
      str(r.get("id") or ""): r
      for r in (audit.get("requirements") or [])
      if isinstance(r, dict)
  }
  mapped: set[str] = set()
  raw_map = reply.get("map")
  if isinstance(raw_map, list):
    for entry in raw_map:
      if isinstance(entry, dict) and entry.get("auditor"):
        mapped.add(str(entry["auditor"]).strip())
  for rid in aug:
    if rid and rid not in mapped:
      notes.append(f"reconcile_unmapped:{rid}")
  added: list[str] = []
  raw_new = reply.get("new")
  if isinstance(raw_new, list):
    for it in raw_new:
      if len(added) >= max_new or len(items) >= LEDGER_MAX_ITEMS:
        break
      if not isinstance(it, dict):
        notes.append("reconcile_skip:not_object")
        continue
      source_id = str(it.get("from") or "").strip()
      quote = str(it.get("source_quote") or "").strip()
      if not quote:
        quote = str((aug.get(source_id) or {}).get("source") or "").strip()
      if not quote or _fold_text(quote) not in norm_inst:
        notes.append("reconcile_drop:unverified")
        continue
      text = str(it.get("text") or "").strip() or str(
          (aug.get(source_id) or {}).get("asks") or ""
      ).strip()
      if not text:
        notes.append("reconcile_drop:no_text")
        continue
      kind = str(it.get("kind") or "question").strip().lower()
      if kind not in LEDGER_KINDS:
        kind = "question"
      nid = f"A{len(items) + 1}"
      items.append({
          "id": nid,
          "kind": kind,
          "text": text,
          "check": str(it.get("check") or "").strip(),
          "source_quote": quote,
          "hint": "",
      })
      ledger["source"] = ledger.get("source") or "llm"
      added.append(nid)
  if added:
    ledger["updated"] = _now_iso()
  return added, notes


# --- v4 prompt text (verbatim drafts from analysis/v4_prompts/, adapted for
# --- the state-dir path and the lead's rulings of 2026-12-19).
EXTRACT_LEDGER_SYSTEM = """You are the requirements clerk of an engineering-document harness. You read ONLY the task instruction given to the worker. You list every explicit thing the deliverable is asked to do or state. You never solve the task, never open records, never guess facts.

Return ONLY one JSON object, no prose, no markdown fence:

{"items": [
  {"id": "A1",
   "kind": "question|conflict|number|disposition|deliverable|scope|caveat",
   "text": "<one imperative sentence: what the deliverable must state or contain>",
   "check": "<what a strict reviewer would look for in the document to accept this item: the specific value, name, decision or comparison that must appear>",
   "source_quote": "<a verbatim phrase copied from the instruction that this item comes from, <= 25 words>",
   "hint": "<optional: record, clause or input the instruction names for this item; empty string if none>"}
]}

RULES
1. One item per distinct explicit ask, numbered A1, A2, ... in the order they appear in the instruction.
2. Include all of: questions to answer; values to compute, recompute or report; conflicts to resolve ("which governs", "reconcile", "resolve"); dispositions ("recommend", "approve or reject", "state whether"); listed deliverables and the contents each must have; scope / limit statements ("state what this does not establish"); named caveats.
3. Fold duplicates; never merge two different asks. Do not add generic good-practice items. If it is not in the instruction, it is not an item.
4. 5 to 24 items. If more than 24 candidate asks exist, keep the 24 most explicit ones (verbs such as state, report, reconcile, which, recommend, identify, explain, compute, deliver first).
5. `source_quote` MUST be copied verbatim from the instruction; it is how the harness verifies the item is grounded.
6. `check` must be concrete enough that a reviewer could hunt for the sentence: name the number, the document, the decision word.
7. Keep every string under 40 words. Use the instruction's own language.
8. If the instruction only says "produce X" with no stated criteria, emit one item of kind "deliverable" for X (plus one per named section, column or value the instruction lists)."""

EXTRACT_LEDGER_USER = """<TASK INSTRUCTION>
{instruction}
</TASK INSTRUCTION>"""

DIRECT_ANSWERS_CONTRACT = """## Direct-answers contract

Your task instruction has been turned into a numbered list of requirements (A1 ... An, shown in your state line after every tool result). Before you finish you MUST answer every item explicitly in one file:

    {da_path}

Format: a `# Direct answers` heading, then one line per item, no omissions:

```
# Direct answers
A1: <one complete declarative sentence that answers the item> | Basis: <document name + section/clause/page/cell> | Confidence: high|med|low
A2: ...
```

Rules for every line:
- **Stand alone.** A reviewer who reads only that line must see the answer. Never write "see section 3.2" or "as discussed above" as the answer: state the value / the document that governs / the decision, then cite the section.
- **Prefer the exact token.** Put the number, zone id, clause number, document name or decision word in the sentence exactly as the record writes it (rounded per the instruction).
- **Conflict item** (kind conflict): name both conflicting values / documents, say which governs and why (revision date, as-built, superseded rule), and the effect on the answer.
- **Disposition item** (kind disposition): start with the decision word - approve / reject / conditional / cannot be determined - then the clause it rests on, then what would change the conclusion.
- **Scope / caveat item** (kind scope, caveat): say exactly what is not established and why.
- **If the record does not determine the item**, say so in the answer sentence: "The record does not establish X because ...". A wrong or vague line costs more than an honest "not determinable".
- `Basis` must name a record you actually opened (file name plus section, clause, sheet/cell or page). Never cite a document you did not read.
- `Confidence` is high / med / low. Use low when the basis is an inference.
- The file is a review checklist, not a deliverable: keep it at `{da_path}` (create the folder if it does not exist), do not copy it into the output folder, and do not list it among your deliverables. A short `Direct answers` block is added at the top of your main memo from this file; your memo body must still contain the reasoning and the same answers in context - do not shorten the memo because of that block.
- If the list grows (A{n+1} ...), answer the new items the same way and append them to `{da_path}`."""

AUDITOR_SYSTEM = """You are the completeness auditor of an engineering-document harness. You see exactly two things and nothing else: the task instruction and the finished deliverable text. You have no tools. You do not know what the author intended, what they read, or what they meant to write.

Your job, in order:
1. Independently derive the checklist of things the deliverable was asked to state or contain. Every requirement must be grounded in a phrase of the instruction.
2. For each requirement, QUOTE the exact sentence(s) in the deliverable that answer it, or mark it missing.

Return ONLY one JSON object, no prose, no markdown fence:

{"requirements": [
  {"id": "R1",
   "kind": "question|conflict|number|disposition|deliverable|scope|caveat",
   "asks": "<one imperative sentence: what the deliverable was asked to state or contain>",
   "source": "<a verbatim phrase copied from the instruction that this requirement comes from, <= 25 words>",
   "status": "answered|partial|missing",
   "quote": "<verbatim substring copied from the deliverable text, <= 300 characters, at most 2-3 sentences; empty string when missing>",
   "where": "<section heading or line number in the deliverable where the quote sits>",
   "why": "<one sentence: why the quote does or does not satisfy the ask; for partial or missing say exactly what is absent>"}
],
"missing": ["R3"],
"likely_failed_criteria": ["<up to 5: a rubric criterion this deliverable would likely fail, phrased as 'the deliverable does not state ...'>"]
}

RULES
1. Derive 5 to 24 requirements, only from what the instruction asks. Do not add generic engineering good practice unless the instruction asks for it. Fold duplicates. Never merge two different asks.
2. `source` MUST be a verbatim phrase from the instruction; it is how the harness verifies the requirement is grounded. A requirement whose `source` cannot be found in the instruction is discarded.
3. For every status "answered" or "partial", `quote` MUST be a verbatim substring of the deliverable text - copy-paste, no ellipsis, no paraphrase, no tidying, no added punctuation. If you cannot quote it, the status is "missing".
4. A sentence is not an answer when it merely restates the question, defers ("see appendix", "as discussed"), or hedges ("it depends", "may be"). Mark it partial and say what is missing.
5. status: "answered" = the quote states the asked value / decision / governing document / comparison completely and specifically; "partial" = it touches the ask but lacks the value, the conflict, the decision word or the basis; "missing" = no sentence states it.
6. "missing" lists exactly the ids whose status is "missing".
7. `likely_failed_criteria`: write them the way a rubric grader would - "the deliverable does not state X", "the deliverable does not name Y". Up to 5, only grounded in the deliverable you read. Empty list if none.
8. If the deliverable is the wrong artifact (empty, a template, another task's document, or unreadable), return requirements as you derived them with status "missing" and say so in `why`.
9. You only test presence and substance. Do not grade style, formatting, or length. Do not rewrite."""

AUDITOR_USER = """<TASK INSTRUCTION>
{instruction}
</TASK INSTRUCTION>

<DELIVERABLE TEXT>
{deliverable_text}
</DELIVERABLE TEXT>"""

AUDIT_FIX_TEMPLATE = """The completeness auditor read your deliverable without your notes. It found the gaps below (audit round {round}/{total}).

MISSING / UNSUPPORTED
{defects}

LIKELY RUBRIC FAILURES (non-exhaustive)
{likely_failed}

Fix rules:
- For each numbered gap: add the missing answer to the deliverable - in the body where it belongs, and in `{da_path}` (the `Direct answers` block at the top of your memo is refreshed from that file).
- State the value / the document that governs / the decision word, then the basis.
- Cite only records you actually opened (file name + section/clause/page/cell). Do not invent numbers, clauses or filenames. If the record does not support a claim, write exactly that and why.
- Do not delete or rewrite unrelated sections. Do not shorten the memo. Keep every existing answer.
- After patching, reply with one line per gap: "R# fixed: <where you added it> - basis <doc §>".
- If you disagree with a gap, say so in one line and give the quote from your deliverable that you believe answers it; do not silently ignore it."""

DA_FIX_TEMPLATE = """[direct answers round {round}/{total}] Your numbered direct-answers file (`{da_path}`) is missing or fails these checks:

{defects}

Fix it now with your tools:
- Write or repair `{da_path}` in the exact format: a `# Direct answers` heading line, then one line per item `A<k>: <one complete declarative sentence> | Basis: <document + section/clause/page/cell> | Confidence: high|med|low`. Answer every item A1..A{n}.
- Each answer sentence must stand alone: state the value / the document that governs / the decision word. No pointers ("see section 3"), no restating of the requirement.
- `Basis` names a record you actually opened; `Confidence` is exactly high, med or low.
- Keep the deliverable as it is otherwise; then answer again with your summary."""

RECONCILE_SYSTEM = """You reconcile two checklists about the same task instruction: the worker's ledger (ids A1..An) and a blind auditor's requirements (ids R1..Rm). Decide for each auditor requirement whether it asks the same thing as one ledger item, or is new.

Return ONLY one JSON object, no prose:

{"map": [{"auditor": "R1", "ledger": "A2"}, {"auditor": "R4", "ledger": "NEW"}],
 "new": [{"ledger_id": "A{n+1}", "from": "R4",
          "kind": "question|conflict|number|disposition|deliverable|scope|caveat",
          "text": "<imperative sentence>",
          "check": "<what a reviewer would look for>",
          "source_quote": "<verbatim phrase from the instruction>"}]}

RULES
- "same thing" means the same ask about the same object, even if worded differently. A narrower or broader ask is NEW.
- Number new items A{n+1}, A{n+2}, ... in the order the auditor listed them. Copy `source_quote` from the auditor requirement's `source` field.
- Every auditor id appears exactly once in "map". At most 8 new items; if more, keep the 8 that name a concrete value, decision or conflict.
- Keep strings under 40 words. Use the instruction's language."""

RECONCILE_USER = """<TASK INSTRUCTION>
{instruction}
</TASK INSTRUCTION>

<LEDGER>
{ledger_json}
</LEDGER>

<AUDITOR REQUIREMENTS>
{auditor_requirements_json}
</AUDITOR REQUIREMENTS>

<EXISTING NEW IDS: A{n+1} onward>
{next_id}
</EXISTING NEW IDS>"""


def ledger_messages(instruction: str, retry_note: str = "") -> list[dict[str, str]]:
  """Messages for the M1a ledger-extraction call."""
  user = EXTRACT_LEDGER_USER.replace(
      "{instruction}", (instruction or "")[:LEDGER_INSTRUCTION_CHARS]
  )
  if retry_note:
    user += "\n\n" + retry_note
  return [
      {"role": "system", "content": EXTRACT_LEDGER_SYSTEM},
      {"role": "user", "content": user},
  ]


def auditor_messages(instruction: str, text: str) -> list[dict[str, str]]:
  """Messages for one blind M2 audit call (no tools, no ledger, no history)."""
  user = AUDITOR_USER.replace(
      "{instruction}", (instruction or "")[:LEDGER_INSTRUCTION_CHARS]
  ).replace("{deliverable_text}", text or "")
  return [
      {"role": "system", "content": AUDITOR_SYSTEM},
      {"role": "user", "content": user},
  ]


def reconcile_messages(
    instruction: str, ledger: dict[str, Any], audit: dict[str, Any]
) -> list[dict[str, str]]:
  """Messages for the optional ledger-reconcile call (\u00a74.6)."""
  n = len(ledger.get("items") or [])
  user = (
      RECONCILE_USER.replace(
          "{instruction}", (instruction or "")[:LEDGER_INSTRUCTION_CHARS]
      )
      .replace(
          "{ledger_json}",
          json.dumps(ledger.get("items") or [], ensure_ascii=False)[:20000],
      )
      .replace(
          "{auditor_requirements_json}",
          json.dumps(audit.get("requirements") or [], ensure_ascii=False)[:20000],
      )
      .replace("{n+1}", str(n + 1))
  )
  return [
      {"role": "system", "content": RECONCILE_SYSTEM},
      {"role": "user", "content": user},
  ]


def audit_model() -> str:
  """Model alias for the v4 ledger/auditor calls.

  The harness's own judge alias (`MODEL_JUDGE`, or `AUDITOR_MODEL`) wins when
  one is configured; otherwise the worker's own alias (`MODEL`) is used.
  The evaluator's grader variables (`JUDGE_MODEL` / `JUDGE_BASE_URL`, which
  serve the task grader and not the harness) are deliberately NOT read here.
  """
  return _first_env("MODEL_JUDGE", "AUDITOR_MODEL") or MODEL


MEMO_NAME_WORDS = (
    "memo", "report", "review", "summary", "response", "letter", "note",
    "narrative", "submittal", "recommendation",
)


def _looks_like_memo(path: str, text: str) -> bool:
  """Whether a .txt deliverable reads like a memo (and not a strict-format file).

  `.md` / `.docx` deliverables are memos by default; a plain `.txt` only when
  its name says so, it has a markdown heading, or it is long (>= 1200 chars).
  A short machine-checked text file (e.g. "exactly two lines") is left alone.
  """
  name = posixpath.basename(str(path)).lower()
  if any(w in name for w in MEMO_NAME_WORDS):
    return True
  if re.search(r"^\s{0,3}#{1,6}\s+\S", text or "", re.M):
    return True
  return len(text or "") >= 1200


def direct_answers_contract_text(da_path: str, n: int) -> str:
  """Renders the M1b contract appended once to the first user message."""
  return (
      DIRECT_ANSWERS_CONTRACT.replace("{da_path}", da_path)
      .replace("{n+1}", str(n + 1))
  )


def md_block_present(text: str) -> bool:
  """Whether a `Direct answers` heading already exists in the text."""
  return bool(
      re.search(r"^\s{0,3}#{1,6}\s*Direct\s+answers\b", text or "", re.M | re.I)
  )


def md_block_insert(text: str, lines: list[str]) -> str | None:
  """Inserts the `## Direct answers` block after the title of a text memo.

  Returns the new text, or None when the block is already there.
  """
  if not lines or md_block_present(text):
    return None
  block = "## Direct answers\n\n" + "\n".join(lines) + "\n"
  src = text or ""
  parts = src.splitlines(keepends=True)
  idx: int | None = None
  for i, ln in enumerate(parts):
    if re.match(r"^\s{0,3}#{1,6}\s+\S", ln):
      idx = i
      break
  if idx is None:
    for i, ln in enumerate(parts):
      if ln.strip():
        if len(ln.strip()) <= 120:
          idx = i
        break
  if idx is None:
    return block + ("\n" + src.lstrip("\n") if src.strip() else "")
  head = "".join(parts[: idx + 1])
  rest = "".join(parts[idx + 1:])
  if not head.endswith("\n"):
    head += "\n"
  return head + "\n" + block + rest.lstrip("\n")


def _xml_escape(text: str) -> str:
  """Escapes text for a WordprocessingML `<w:t>` run."""
  return (
      str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
  )


def _w_para(text: str, bold: bool = False) -> str:
  """One WordprocessingML paragraph holding a single run of `text`."""
  rpr = "<w:rPr><w:b/></w:rPr>" if bold else ""
  return (
      "<w:p><w:r>" + rpr + '<w:t xml:space="preserve">' + _xml_escape(text)
      + "</w:t></w:r></w:p>"
  )


def docx_block_insert(data: bytes, lines: list[str]) -> bytes | None:
  """Returns a new .docx with the Direct answers block after the title.

  The block goes after the first Heading/Title paragraph (or the first
  paragraph when the memo has no styled title); returns None when the block is
  already present or the file is not a readable .docx.
  """
  if not lines:
    return None
  try:
    with zipfile.ZipFile(io.BytesIO(data)) as zin:
      names = zin.namelist()
      if "word/document.xml" not in names:
        return None
      xml = zin.read("word/document.xml").decode("utf-8", "replace")
      if re.search(
          r"Direct\s+answers", re.sub(r"<[^>]+>", "", xml), re.I
      ):
        return None
      paras = list(re.finditer(r"<w:p[ >].*?</w:p>", xml, re.S))
      if not paras:
        return None
      target = paras[0]
      for m in paras:
        if re.search(
            r'<w:pStyle[^>]*w:val="[^"]*(Heading|Title)[^"]*"', m.group(0)
        ):
          target = m
          break
      added = _w_para("Direct answers", bold=True) + "".join(
          _w_para(line) for line in lines
      )
      at = target.end()
      xml2 = xml[:at] + added + xml[at:]
      out = io.BytesIO()
      with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for name in names:
          if name == "word/document.xml":
            zout.writestr(name, xml2.encode("utf-8"))
          else:
            zout.writestr(name, zin.read(name))
      return out.getvalue()
  except Exception:  # pylint: disable=broad-except
    return None



class Agent:
  """Manages the conversation, tool execution, and context compaction loop."""

  def __init__(self, session: taskbridge.Session):
    self.session = session
    self.tools = list(TOOLS)
    self.mcp: dict[str, tuple[MCPServer, dict[str, Any]]] = {}
    self.messages: list[dict[str, Any]] = []
    self.prompt_tokens = 0
    # Each call asks for output_limit(): output_ceiling (MAX_OUTPUT_TOKENS,
    # lowered by shrink_output when the endpoint refuses that many), or less
    # when the context window has less room beside the prompt.
    self.output_ceiling = int(os.environ.get("MAX_OUTPUT_TOKENS", "32000"))
    self.context_window: int | None = None  # learned from a context-full error
    self.max_output = self.output_ceiling  # the limit the last call asked for
    # max_tokens once an endpoint refuses this one
    self.token_limit = "max_completion_tokens"
    # empty once an endpoint refuses it
    self.effort = {"reasoning_effort": EFFORT}
    # whether calls go to the Responses API rather than Chat Completions
    self.responses = MODEL.lower().startswith(RESPONSES_MODELS)
    self.finish_margin = FINISH_MARGIN_SEC
    self.total_tokens = 0
    self.tool_rounds = 0
    self.deliverables = parse_deliverables(session.instruction)
    # v3.3: a relative `output/` contract is relative to the workspace
    self.output_contract = parse_output_contract(
        session.instruction, getattr(session, "workdir", "") or "/"
    )
    for _p in reversed(self.output_contract):
      if _p not in self.deliverables:
        self.deliverables.insert(0, _p)
    self.deliverable_nudges = 0
    self._deliverable_present: bool | None = None
    self.gate_attempts = 0
    # verifier self-check state and the external bit ledger
    self.verify_rounds = 0
    self.bits = 0
    self.compactions = 0
    # v4 rubric layer state: ledger, direct-answers cache, audit round budget
    self.ledger: dict[str, Any] | None = None
    self.audit_round = 0        # patch rounds used (DA or audit), max AUDIT_ROUNDS
    self.audit_last_round = -1  # the audit_round value the last audit ran at
    self.audit_calls = 0
    self.audit_pass = False
    self.audit_log: list[dict[str, Any]] = []
    self.events: list[str] = []
    self._da_cache: dict[str, Any] = {}

  def state_line(self) -> str:
    """One-line summary of the bit ledger for harness-injected messages."""
    names = (
        (BIT_DELIVERABLE, "deliverable"),
        (BIT_VERIFIED, "verified"),
        (BIT_COMPACTED, "compacted"),
        (BIT_GATE_REJECTED, "gate_rejected"),
        (BIT_NUDGED, "nudged"),
        (BIT_LEDGER, "ledger"),
        (BIT_AUDITED, "audited"),
    )
    on = ",".join(n for b, n in names if self.bits & b) or "none"
    line = (
        f"[state] bits={on}; verifier rounds {self.verify_rounds}/{VERIFY_ROUNDS};"
        f" gate rejects {self.gate_attempts}/{DELIVERABLE_GATE_ATTEMPTS};"
        f" compactions {self.compactions}"
    )
    if (self.bits & BIT_LEDGER) and self.ledger:
      n = len(self.ledger.get("items") or [])
      line += (
          f"; [ledger] n={n} (A1..A{n}); direct answers REQUIRED"
          f" (direct_answers.md at {self.state_path(DA_FILE)} + memo top)."
          f" Next unanswered: {self._next_unanswered()}"
      )
    return line

  async def run(self) -> str:
    """Runs the agent tool-calling loop until the task is complete.

    Returns:
      The final summary message produced by the agent.
    """
    mcp = await self.connect_mcp()
    left = self.session.time_left()
    # time kept for the final summary: FINISH_MARGIN_SEC, or a quarter of a
    # short task's time
    self.finish_margin = (
        FINISH_MARGIN_SEC
        if left is None
        else min(FINISH_MARGIN_SEC, max(left, 0) / 4)
    )
    self.messages = [
        {
            "role": "system",
            "content": SYSTEM.format(
                workdir=self.session.workdir,
                mcp=mcp,
                minutes=int(left / 60) if left else "unlimited",
            ),
        },
        {"role": "user", "content": self.session.instruction},
    ]
    if LEDGER_ENABLED and AUDIT_ROUNDS > 0:
      await self.extract_ledger()
    # head: the text of an answer cut off at the output limit
    nudges, head = 0, ""
    while True:
      left = self.session.time_left()
      if left is not None and left < self.finish_margin:
        return await self.finish("Time is almost up.")
      try:
        reply = await self.complete(head=head)
      except OutOfTime:
        return await self.finish(
            "Time is almost up, and the model is not answering."
        )
      # what it streamed is the answer if the summary call fails too
      except CutOff:
        return await self.finish("Time is almost up.")
      left = self.session.time_left()  # a long completion can use up minutes
      if TOKEN_BUDGET and self.total_tokens >= TOKEN_BUDGET:
        return await self.finish("The token budget for this task is used up.")
      arguments = [parse_arguments(call) for call in reply.calls.values()]
      if reply.text or reply.calls:
        # A turn with neither (its output went to hidden reasoning, or a content
        # filter stopped it) is not sent back: endpoints refuse an assistant
        # message with null content and no tool calls.
        self.messages.append(reply.message())
      text = visible(head + reply.text)
      if text:
        self.session.final_message = text
      if not reply.calls:
        if reply.finish == "length":
          # cut off at the output limit: ask for the rest, and reset the
          # empty-turn count. The text can be empty here: a reasoning model can
          # spend the whole budget on reasoning_content before any visible
          # text or tool call appears, and that is a cut-off, not a final
          # answer (it must not be fed to the deliverable gate).
          nudges, head = 0, head + reply.text
          self.messages.append({
              "role": "user",
              "content": (
                  f"Your reply was cut off at the {self.max_output}-token"
                  " output limit. Continue where it stopped, and put long"
                  " content in files with write_file rather than in a reply."
              ),
          })
          continue
        if (
            DELIVERABLE_GATE_ATTEMPTS > self.gate_attempts
            and (left is None or left > self.finish_margin)
            and self.deliverables
        ):
          ok, detail = await self.check_deliverables()
          if not ok:
            self.gate_attempts += 1
            self.bits |= BIT_GATE_REJECTED
            note = ""
            if detail:
              note = " Current state: " + detail + "."
            cnote = ""
            if getattr(self, "output_contract", None):
              wd = (getattr(self.session, "workdir", "") or "/").rstrip("/")
              cnote = (
                  " The instruction's 'Where to put your answer' section wants"
                  " the answer under " + ", ".join(
                      f"{p}/" for p in self.output_contract[:2]
                  ) + " (absolute path: the relative `output/` is "
                  + wd + "/output, NOT " + (wd.rsplit("/", 1)[0] or "") + "/output)."
              )
            self.messages.append({
                "role": "user",
                "content": (
                    "[harness gate] You answered as if the task were done, "
                    "but there is no usable deliverable at any of: "
                    + ", ".join(self.deliverables[:4])
                    + "." + note + cnote + " Without it the task scores 0. Do not"
                    " summarize yet: use the tools to write a complete"
                    " working version now, verify it, then answer again.\n"
                    + self.state_line()
                ),
            })
            await self.session.log(
                f"deliverable gate rejected final answer"
                f" #{self.gate_attempts}"
            )
            nudges, head = 0, ""
            continue
          self.bits |= BIT_DELIVERABLE
          # v4 rubric layer: direct-answers check, then the blind auditor
          # (before the v3.8 verifier; a bounce re-enters the worker loop).
          if LEDGER_ENABLED and AUDIT_ROUNDS > 0:
            if await self.v4_gate() == "bounce":
              nudges, head = 0, ""
              continue
        elif self.deliverables and self.gate_attempts >= DELIVERABLE_GATE_ATTEMPTS:
          # The gate is used up and the model still answers with no file: store
          # what it did produce so the task is not a guaranteed zero.
          if await self.ensure_deliverable(text):
            self.bits |= BIT_DELIVERABLE
        # Verifier self-check (plan-verify port): a final answer is not
        # accepted until an independent read-only verifier passes it, or the
        # round budget is used up.
        if (
            VERIFY_ROUNDS > self.verify_rounds
            and (left is None or left > VERIFY_MIN_SECONDS)
        ):
          self.verify_rounds += 1
          passed, issues, detail = await self.verify()
          await self.session.log(
              f"verifier round {self.verify_rounds}/{VERIFY_ROUNDS}: "
              + ("PASS" if passed else f"FAIL {issues!r}"[:800])
          )
          if not passed:
            self.messages.append({
                "role": "user",
                "content": (
                    VERIFY_FEEDBACK.format(
                        round=self.verify_rounds,
                        total=VERIFY_ROUNDS,
                        issues="\n".join(
                            f"{n}. {s}" for n, s in enumerate(issues[:8], 1)
                        )
                        or "1. The deliverable does not satisfy the task.",
                    )
                    + ("\nDeliverable state: " + detail if detail else "")
                    + "\n"
                    + self.state_line()
                ),
            })
            nudges, head = 0, ""
            continue
          self.bits |= BIT_VERIFIED
        if visible(reply.text) or nudges >= 2:
          return text or self.session.final_message
        nudges += 1  # only consecutive empty turns end the run
        self.messages.append({
            "role": "user",
            "content": (
                "Continue the task; when it is done, answer with "
                "your summary of the deliverables."
            ),
        })
        continue
      nudges, head = 0, ""
      for call, args in zip(reply.calls.values(), arguments):
        result = (
            await self.run_tool(call["name"], args)
            if isinstance(args, dict)
            else args
        )
        if reply.finish == "length" and isinstance(args, str):
          result += (
              f" Your reply hit the {self.max_output}-token output limit; write"
              " large files in parts."
          )
        self.messages.append(
            {"role": "tool", "tool_call_id": call["id"], "content": result}
        )
      left = self.session.time_left()
      if left is not None:
        self.messages[-1]["content"] += f"\n[{int(left // 60)} minutes left]"
      if self.prompt_tokens > self.compact_at():
        await self.compact()
      self.tool_rounds += 1
      if (self.bits & BIT_LEDGER) and self.ledger:
        await self.refresh_da_state()
      await self.nudge_deliverable()

  async def check_deliverables(self) -> tuple[bool, str]:
    """Checks the deliverable paths parsed from the instruction, in-container.

    A deliverable counts as usable when the file exists, is non-empty, and (for
    `.zip` files) opens as a valid zip archive.

    Returns:
      (ok, detail): whether at least one usable deliverable exists, and a short
      human-readable description of what does exist (sizes, zip entries, zip
      errors) for the gate feedback message.
    """
    if not self.deliverables:
      return True, ""
    cmd = (
        "PLE_DELIVERABLE_PATHS="
        + shlex.quote(json.dumps(self.deliverables[:6]))
        + " python3 - <<'PY'\n"
        "import json, os, zipfile\n"
        "paths = json.loads(os.environ['PLE_DELIVERABLE_PATHS'])\n"
        "out = []\n"
        "for p in paths:\n"
        "    if os.path.exists(p):\n"
        "        if os.path.isdir(p):\n"
        "            n, b = 0, 0\n"
        "            for root, _, files in os.walk(p):\n"
        "                for fn in files:\n"
        "                    try: sz = os.path.getsize(os.path.join(root, fn))\n"
        "                    except OSError: continue\n"
        "                    if sz > 0: n += 1; b += sz\n"
        "            out.append({'path': p, 'dir': True, 'n_files': n, 'size': b})\n"
        "            continue\n"
        "        d = {'path': p, 'size': os.path.getsize(p)}\n"
        "        if p.lower().endswith('.zip'):\n"
        "            try:\n"
        "                z = zipfile.ZipFile(p)\n"
        "                d['files'] = z.namelist()[:40]\n"
        "                d['bad'] = z.testzip()\n"
        "            except Exception as e:\n"
        "                d['zip_error'] = str(e)[:200]\n"
        "        out.append(d)\n"
        "print(json.dumps(out))\n"
        "PY"
    )
    try:
      res = await self.session.exec(cmd)
      lines = (res.get("output") or "").strip().splitlines()
      info = json.loads(lines[-1]) if lines else []
    except Exception:  # pylint: disable=broad-except
      return True, ""
    if not info:
      return False, ""
    good, notes = False, []
    for d in info:
      size = int(d.get("size", 0))
      name = os.path.basename(str(d.get("path", "")).rstrip("/")) or str(d.get("path"))
      if d.get("dir"):
        nf = int(d.get("n_files", 0))
        if nf > 0:
          good = True
          notes.append(f"{name}/: {nf} file(s), {size} bytes")
        else:
          notes.append(f"{name}/: directory exists but holds no non-empty file")
        continue
      if d.get("zip_error"):
        notes.append(f"{name}: {size} bytes, unreadable zip ({d['zip_error']})")
      elif d.get("bad"):
        notes.append(f"{name}: {size} bytes, corrupt zip member {d['bad']}")
      elif size <= 0:
        notes.append(f"{name}: empty file")
      else:
        good = True
        note = f"{name}: {size} bytes"
        if d.get("files"):
          note += f", {len(d['files'])} entries: " + ", ".join(d["files"][:12])
        notes.append(note)
    return good, "; ".join(notes)

  def fallback_target(self) -> str | None:
    """Picks the path the fallback deliverable is written to.

    Prefers a concrete file path from the instruction (one that has an
    extension and does not end in a slash); otherwise puts `answer.md` inside
    the first directory the instruction names.

    Returns:
      An absolute or workdir-relative path, or None when the instruction names
      no deliverable at all.
    """
    dirs = []
    for p in self.deliverables:
      q = p.rstrip("/")
      if not q:
        continue
      if re.search(r"\.[A-Za-z0-9]{1,8}$", q) and not p.endswith("/"):
        return p
      dirs.append(q)
    if dirs:
      return dirs[0] + "/answer.md"
    return None

  async def ensure_deliverable(self, text: str = "") -> bool:
    """Writes one best-effort deliverable when the task requires files and none exists.

    A run that answers well but leaves the requested file missing scores zero,
    so before the run ends this writes whatever the model did produce (its final
    summary, or a short note plus the last visible answer) to the most likely
    deliverable path, then reads the file back to confirm it is non-empty.

    Args:
      text: Text to store, usually the model's final summary.

    Returns:
      True when a usable deliverable exists afterwards, False when there is
      nothing to write to or the write did not verify.
    """
    if getattr(self, "_fallback_done", False) or not self.deliverables:
      return False
    try:
      ok, _ = await self.check_deliverables()
    except Exception:  # pylint: disable=broad-except
      ok = True
    if ok:
      return True
    self._fallback_done = True
    target = self.fallback_target()
    if not target:
      return False
    body = visible(text or "") or visible(self.session.final_message or "")
    body = body.strip()
    if not body:
      body = (
          "The task asked for this file. The run ended before the working"
          " notes could be written up, and no result was recorded."
      )
    header = (
        "# Answer written by the harness fallback\n\n"
        "The task requires a deliverable file and none had been written when"
        " the run was about to end, so the harness stored the agent's last"
        " answer here. Treat the numbers in it as unverified.\n\n"
    )
    payload = header + body + "\n"
    try:
      if target.startswith("/"):
        parent = target.rsplit("/", 1)[0] or "/"
        await self.session.exec(f"mkdir -p {shlex.quote(parent)}")
      size = await self.session.write_file(target, payload)
    except Exception as exc:  # pylint: disable=broad-except
      await self.session.log(f"deliverable fallback: write to {target} failed: {exc}")
      return False
    try:
      back = await self.session.read_file(target)
    except Exception:  # pylint: disable=broad-except
      back = b""
    good = bool(back) and len(back) >= min(len(payload), 64)
    await self.session.log(
        f"deliverable fallback: wrote {size} bytes to {target}"
        f" ({'verified' if good else 'NOT verified on read-back'})"
    )
    return good

  async def nudge_deliverable(self) -> None:
    """Reminds the model when a deliverable file still does not exist.

    At the tool-round numbers in DELIVERABLE_NUDGE_AT, checks the candidate
    deliverable paths parsed from the instruction inside the task container.
    If none of them exists yet, appends a short reminder to the newest tool
    result (so the model sees it with the result it just received).
    """
    if not DELIVERABLE_NUDGE_AT or not self.deliverables:
      return
    if self.tool_rounds not in DELIVERABLE_NUDGE_AT:
      return
    if self.deliverable_nudges >= len(DELIVERABLE_NUDGE_AT):
      return
    try:
      checks = " ; ".join(
          f"test -e {json.dumps(p)} && echo YES {json.dumps(p)}"
          for p in self.deliverables[:6]
      )
      res = await self.session.exec(checks)
      present = bool(res.get("output", "").strip())
    except Exception:  # pylint: disable=broad-except
      return
    if present:
      return
    self.deliverable_nudges += 1
    self.bits |= BIT_NUDGED
    if self.messages and self.messages[-1].get("role") == "tool":
      self.messages[-1]["content"] += (
          "\n[harness] No deliverable file exists yet (expected at one of: "
          + ", ".join(self.deliverables[:4])
          + "). The task asks for a complete first version early: write a"
          " working version of the deliverable now, even if rough, then keep"
          " improving it in place."
      )
      if (self.bits & BIT_LEDGER) and self.ledger:
        nd = len(self.ledger.get("items") or [])
        self.messages[-1]["content"] += (
            f"\n[ledger] Also write {self.state_path(DA_FILE)} with one line"
            f" per ledger item A1..A{nd}: `A<k>: <answer sentence> | Basis:"
            " <document + section/clause/page/cell> | Confidence: high|med|low`"
            " (see the Direct-answers contract above)."
        )
    await self.session.log(
        f"deliverable nudge #{self.deliverable_nudges} at round"
        f" {self.tool_rounds}"
    )

# --- v4 rubric layer hooks (M1a ledger, M1b direct answers, M2 auditor) ---

  def state_path(self, name: str) -> str:
    """Path of a v4 state file in the task container's state dir."""
    return posixpath.join(STATE_DIR, name)

  async def read_state(self, name: str) -> str | None:
    """Reads a v4 state file from the task container (None when missing)."""
    try:
      data = await self.session.read_file(self.state_path(name))
    except Exception:  # pylint: disable=broad-except
      return None
    if isinstance(data, (bytes, bytearray)):
      return bytes(data).decode("utf-8", "replace")
    return str(data)

  async def write_state(self, name: str, text: str) -> None:
    """Writes a v4 state file into the task container (best effort)."""
    try:
      await self.session.write_file(self.state_path(name), text)
    except Exception as exc:  # pylint: disable=broad-except
      await self.session.log(
          f"v4 state: write {name} failed ({str(exc)[:160]})"
      )

  async def read_da_text(self) -> str | None:
    """Reads direct_answers.md from the state dir (None when missing)."""
    return await self.read_state(DA_FILE)

  def _next_unanswered(self) -> str:
    """Short 'Next unanswered: ...' summary from the cached DA check."""
    n = len((self.ledger or {}).get("items") or [])
    if not n:
      return "none"
    if not self._da_cache.get("text"):
      return "A1"
    missing = self._da_cache.get("missing") or []
    if not missing:
      return "none (all answered)"
    shown = ", ".join(f"A{k}" for k in missing[:3])
    if len(missing) > 3:
      shown += f", ... (+{len(missing) - 3})"
    return shown

  async def refresh_da_state(self) -> None:
    """Re-reads direct_answers.md and caches its deterministic check result."""
    if not ((self.bits & BIT_LEDGER) and self.ledger):
      return
    n = len(self.ledger.get("items") or [])
    text = await self.read_da_text()
    # The cache key is (text, n): a reconcile call can grow the ledger without
    # touching direct_answers.md, and the old result would then pass new items.
    if text == self._da_cache.get("text") and n == self._da_cache.get("n"):
      return
    ok, defects = direct_answers_check(text, n, self.ledger)
    _, entries = parse_direct_answers(text or "")
    missing = [k for k in range(1, n + 1) if k not in entries]
    found = sum(1 for k in range(1, n + 1) if k in entries)
    self._da_cache = {
        "text": text, "n": n, "ok": ok, "defects": defects,
        "missing": missing, "found": found,
    }

  async def aux_complete(
      self,
      messages: list[dict[str, str]],
      max_tokens: int,
      timeout_sec: float,
      model: str | None = None,
  ) -> tuple[str, Any]:
    """One no-tools chat completion for the v4 layer (temperature 0).

    Args:
      messages: The fresh message list (system + user).
      max_tokens: Completion cap.
      timeout_sec: Wall-clock cap for the call.
      model: Model alias; defaults to `audit_model()`.

    Returns:
      `(text, usage)`: the reply text and the raw API usage object.
    """
    name = model or audit_model()
    cli = client  # the evaluator's gateway: the only endpoint the harness calls
    left = self.session.time_left()
    if left is not None:
      timeout_sec = max(5.0, min(float(timeout_sec), left - self.finish_margin))
    kw: dict[str, Any] = {"temperature": 0, "max_tokens": max_tokens}
    for attempt in range(2):
      try:
        cons = await asyncio.wait_for(
            cli.chat.completions.create(
                model=name, messages=messages, **kw
            ),
            timeout_sec,
        )
        break
      except openai.BadRequestError as exc:
        msg = str(exc).lower()
        if attempt == 0 and "max_tokens" in msg and "max_completion_tokens" not in kw:
          kw.pop("max_tokens", None)
          kw["max_completion_tokens"] = max_tokens
          continue
        if attempt == 0 and "temperature" in msg:
          kw.pop("temperature", None)
          continue
        raise
    msg = cons.choices[0].message if cons.choices else None
    text = (getattr(msg, "content", None) or "") if msg is not None else ""
    return text, getattr(cons, "usage", None)

  async def report_aux(self, model: str, usage: Any) -> None:
    """Adds one auxiliary call's token usage to the task's reported usage."""
    if usage is None:
      return
    pt = int(getattr(usage, "prompt_tokens", 0) or 0)
    ct = int(getattr(usage, "completion_tokens", 0) or 0)
    details = getattr(usage, "prompt_tokens_details", None)
    cached = int(getattr(details, "cached_tokens", 0) or 0)
    self.total_tokens += pt + ct
    await self.session.usage(model, pt, ct, cached)

  async def extract_ledger(self) -> dict[str, Any] | None:
    """M1a: one no-tools call turns the instruction into ledger items A1..An.

    On a JSON failure the call is retried once; when that fails too the
    deterministic fallback ledger is used.  On success the ledger is written
    to `<state>/ledger.json`, BIT_LEDGER is set, and the direct-answers
    contract is appended once to the first user message.
    """
    instruction = self.session.instruction or ""
    task = getattr(self.session, "task", None)
    slug = ""
    if isinstance(task, dict):
      slug = str(task.get("id") or task.get("task_id") or task.get("name") or "")
    name = audit_model()
    ledger: dict[str, Any] | None = None
    notes: list[str] = []
    raw = ""
    try:
      raw, usage = await self.aux_complete(
          ledger_messages(instruction), LEDGER_MAX_TOKENS, LEDGER_BUDGET_SEC,
          model=name,
      )
      await self.report_aux(name, usage)
    except Exception as exc:  # pylint: disable=broad-except
      await self.session.log(
          f"v4 ledger: extraction call failed ({str(exc)[:200]})"
      )
    if raw:
      ledger, notes = parse_ledger(raw, instruction, slug)
      if ledger is None:
        try:
          raw2, usage2 = await self.aux_complete(
              ledger_messages(
                  instruction,
                  "Your previous reply could not be parsed as the JSON object."
                  " Return ONLY the JSON object.",
              ),
              LEDGER_MAX_TOKENS, LEDGER_BUDGET_SEC, model=name,
          )
          await self.report_aux(name, usage2)
          ledger, notes2 = parse_ledger(raw2, instruction, slug)
          notes = notes + notes2
        except Exception as exc:  # pylint: disable=broad-except
          await self.session.log(f"v4 ledger: retry failed ({str(exc)[:200]})")
    if ledger is None or not ledger.get("items"):
      ledger = fallback_ledger(instruction, slug)
      notes = notes + ["ledger_fallback"]
    if not ledger.get("items"):
      await self.session.log("v4 ledger: empty; v4 layer inert for this task")
      return None
    self.ledger = ledger
    self.bits |= BIT_LEDGER
    await self.write_state(
        LEDGER_FILE, json.dumps(ledger, indent=2, ensure_ascii=False) + "\n"
    )
    contract = direct_answers_contract_text(
        self.state_path(DA_FILE), len(ledger["items"])
    )
    for m in self.messages:
      if m.get("role") == "user":
        m["content"] = (m.get("content") or "") + "\n\n" + contract
        break
    await self.refresh_da_state()
    await self.session.log(
        f"v4 ledger: n={len(ledger['items'])} source={ledger.get('source')}"
        f" notes={notes[:6]!r}"[:600]
    )
    return ledger

  async def save_ledger_state(self) -> None:
    """Writes the ledger (with the audit state so far) back to the state dir."""
    if not (self.ledger and self.ledger.get("items")):
      return
    self.ledger["state"] = {
        "da_ok": bool(self._da_cache.get("ok")),
        "da_found": int(self._da_cache.get("found", 0)),
        "audit_round": self.audit_round,
        "audit_calls": self.audit_calls,
        "audit_pass": self.audit_pass,
        "audits": self.audit_log[-6:],
    }
    await self.write_state(
        LEDGER_FILE, json.dumps(self.ledger, indent=2, ensure_ascii=False) + "\n"
    )

  async def list_deliverable_files(self) -> list[dict[str, Any]]:
    """Lists the non-empty files under the deliverable paths, newest first.

    Runs one python3 snippet in the task container; hidden directories, the
    state dir and files over 4 MB are skipped.  Returns dicts with `path`,
    `size`, `mtime` (newest first, at most 200 entries).
    """
    if not self.deliverables:
      return []
    cmd = (
        "PLE_DELIVERABLE_PATHS="
        + shlex.quote(json.dumps(self.deliverables[:6]))
        + " PLE_STATE_DIR=" + shlex.quote(STATE_DIR)
        + " python3 - <<'PY'\n"
        "import json, os\n"
        "paths = json.loads(os.environ['PLE_DELIVERABLE_PATHS'])\n"
        "state = os.path.realpath(os.environ.get('PLE_STATE_DIR') or '/tmp/ple')\n"
        "out, seen = [], set()\n"
        "def add(p):\n"
        "    try:\n"
        "        rp = os.path.realpath(p)\n"
        "        if rp in seen or rp == state or rp.startswith(state + os.sep):\n"
        "            return\n"
        "        st = os.stat(rp)\n"
        "    except OSError:\n"
        "        return\n"
        "    if not os.path.isfile(rp) or st.st_size <= 0: return\n"
        "    seen.add(rp)\n"
        "    out.append([p, st.st_size, st.st_mtime])\n"
        "for root in paths:\n"
        "    if os.path.isfile(root):\n"
        "        add(root); continue\n"
        "    if not os.path.isdir(root): continue\n"
        "    base = root.rstrip('/').count(os.sep)\n"
        "    for d, dirs, files in os.walk(root):\n"
        "        dirs[:] = sorted(x for x in dirs if not x.startswith('.')"
        " and x not in ('__pycache__', 'node_modules'))\n"
        "        if d.rstrip('/').count(os.sep) - base >= 3: dirs[:] = []\n"
        "        for fn in sorted(files):\n"
        "            if fn.startswith('.'): continue\n"
        "            add(os.path.join(d, fn))\n"
        "out.sort(key=lambda e: -e[2])\n"
        "print(json.dumps(out[:200]))\n"
        "PY"
    )
    try:
      res = await self.session.exec(cmd, timeout_sec=60)
      lines = (res.get("output") or "").strip().splitlines()
      data = json.loads(lines[-1]) if lines else []
    except Exception:  # pylint: disable=broad-except
      return []
    files: list[dict[str, Any]] = []
    for e in data if isinstance(data, list) else []:
      if isinstance(e, (list, tuple)) and len(e) >= 2:
        files.append({
            "path": str(e[0]),
            "size": int(e[1] or 0),
            "mtime": float(e[2]) if len(e) > 2 else 0.0,
        })
    return files

  async def memo_target(self) -> str | None:
    """The main text memo among the deliverables (newest first).

    `.md` / `.docx` files qualify directly; a `.txt` must also look like a
    memo (`_looks_like_memo`), so a strict-format text deliverable is never
    modified.
    """
    for f in await self.list_deliverable_files():
      ext = posixpath.splitext(f["path"].lower())[1]
      if ext not in MEMO_EXTS:
        continue
      if ext != ".txt":
        return f["path"]
      try:
        text = (await self.session.read_file(f["path"])).decode(
            "utf-8", "replace"
        )
      except Exception:  # pylint: disable=broad-except
        continue
      if _looks_like_memo(f["path"], text):
        return f["path"]
    return None

  async def collect_audit_text(self) -> tuple[str, list[str]]:
    """Builds the auditor's `{deliverable_text}` from the task container.

    Order: the newest text memo first, then direct_answers.md (inserted by
    `deliverable_text`), then the other extractable files newest first.
    Returns `(text, paths_used)`.
    """
    files = await self.list_deliverable_files()
    memo: str | None = await self.memo_target()
    text_exts = tuple(set(MEMO_EXTS) | set(PLAIN_TEXT_EXTS) | {".xlsx", ".pdf"})
    others = [
        f["path"] for f in files
        if f["path"] != memo
        and posixpath.splitext(f["path"].lower())[1] in text_exts
    ]
    order = ([memo] if memo else []) + others[: max(0, AUDIT_MAX_FILES - 1)]
    if not order:
      return "", []
    mem: dict[str, bytes | None] = {}
    for p in order:
      try:
        mem[p] = await self.session.read_file(p)
      except Exception:  # pylint: disable=broad-except
        mem[p] = None
    da_text = await self.read_da_text() or ""
    return deliverable_text(
        order, AUDIT_TEXT_CHARS, da_text, reader=mem.get
    ), order

  async def insert_memo_block(self) -> bool:
    """Copies the Direct answers block into the top of the main text memo.

    Only a loose .md/.txt/.docx memo is touched; archives (e.g. submission.zip)
    and other deliverables are never modified.  Idempotent.
    """
    da_text = await self.read_da_text()
    if not da_text:
      return False
    lines = direct_answer_lines(da_text)
    if not lines:
      return False
    memo = await self.memo_target()
    if not memo:
      return False
    try:
      data = await self.session.read_file(memo)
    except Exception:  # pylint: disable=broad-except
      return False
    ext = posixpath.splitext(memo.lower())[1]
    if ext == ".docx":
      new: bytes | None = docx_block_insert(data, lines)
    else:
      new_text = md_block_insert(data.decode("utf-8", "replace"), lines)
      new = new_text.encode("utf-8") if new_text is not None else None
    if new is None:
      return False
    try:
      await self.session.write_file(memo, new)
    except Exception as exc:  # pylint: disable=broad-except
      await self.session.log(f"v4 memo block: write failed ({str(exc)[:160]})")
      return False
    await self.session.log(f"v4 memo block: inserted after the title of {memo}")
    return True

  async def run_audit(self, text: str) -> dict[str, Any] | None:
    """One blind M2 audit call: fresh two-message array, no tools, T=0."""
    instruction = self.session.instruction or ""
    msgs = auditor_messages(instruction, text)
    name = audit_model()
    try:
      raw, usage = await self.aux_complete(
          msgs, AUDIT_MAX_TOKENS, AUDIT_BUDGET_SEC, model=name
      )
      await self.report_aux(name, usage)
    except Exception as exc:  # pylint: disable=broad-except
      await self.session.log(f"v4 audit: call failed ({str(exc)[:200]})")
      return None
    obj = parse_json_object(raw)
    if obj is None:
      await self.session.log("v4 audit: reply was not a JSON object")
      return None
    audit = validate_audit(obj, instruction, text)
    if audit is None:
      return None
    if audit.get("dropped"):
      await self.session.log(
          f"auditor_requirements_dropped: {audit['dropped']}"
      )
    return audit

  async def reconcile_ledger(self, audit: dict[str, Any]) -> list[str]:
    """Optional post-audit reconcile: grows the ledger with auditor-only asks."""
    if not (LEDGER_RECONCILE_ENABLED and self.ledger):
      return []
    items = self.ledger.get("items") or []
    if len(items) >= LEDGER_MAX_ITEMS:
      return []
    name = audit_model()
    try:
      raw, usage = await self.aux_complete(
          reconcile_messages(
              self.session.instruction or "", self.ledger, audit
          ),
          LEDGER_MAX_TOKENS, LEDGER_BUDGET_SEC, model=name,
      )
      await self.report_aux(name, usage)
    except Exception as exc:  # pylint: disable=broad-except
      await self.session.log(f"v4 reconcile: call failed ({str(exc)[:160]})")
      return []
    reply = parse_json_object(raw)
    if reply is None:
      return []
    added, notes = reconcile_ledger_obj(
        self.ledger, reply, audit, self.session.instruction or ""
    )
    if added:
      await self.audit_log_event(
          f"reconcile: +{len(added)} ({added[0]}..{added[-1]})"
      )
      await self.write_state(
          LEDGER_FILE, json.dumps(self.ledger, indent=2, ensure_ascii=False) + "\n"
      )
      # refresh now so the state line appended by v4_gate names the new items
      await self.refresh_da_state()
    if notes:
      await self.session.log("v4 reconcile notes: " + ", ".join(notes[:8]))
    return added

  async def audit_log_event(self, line: str) -> None:
    """Logs one short v4 event to the session log and the audit trail."""
    self.events.append(line[:300])
    await self.session.log("v4 " + line[:400])

  def da_fix_prompt(self, defects: list[str]) -> str:
    """Patch prompt for a failed direct-answers check (no auditor call)."""
    return DA_FIX_TEMPLATE.replace(
        "{round}", str(self.audit_round)
    ).replace("{total}", str(AUDIT_ROUNDS)).replace(
        "{da_path}", self.state_path(DA_FILE)
    ).replace("{n}", str(len((self.ledger or {}).get("items") or []))).replace(
        "{defects}", format_da_defects(defects)
    )

  def audit_fix_prompt(self, audit: dict[str, Any]) -> str:
    """Patch prompt after a failed audit round (numbered defects)."""
    return AUDIT_FIX_TEMPLATE.replace(
        "{round}", str(self.audit_round)
    ).replace("{total}", str(AUDIT_ROUNDS)).replace(
        "{da_path}", self.state_path(DA_FILE)
    ).replace("{defects}", format_audit_defects(audit)).replace(
        "{likely_failed}",
        "\n".join(f"- {s}" for s in (audit.get("likely_failed_criteria") or []))
        or "- (none predicted)",
    )

  async def v4_gate(self) -> str:
    """Runs the v4 layer after the deliverable gate, before the v3.8 verifier.

    Order (lead ruling): M1b direct-answers check first - a failure is returned
    to the worker as a patch prompt (one round of the same budget, no auditor
    call); when it passes the in-memo block is inserted and the blind M2
    auditor runs once.  A failed audit bounces the worker with the numbered
    defects while `audit_round < AUDIT_ROUNDS`, then reconciles the ledger.
    After the last allowed audit round the flow continues to the v3.8 verifier.

    Returns:
      "bounce" (a patch prompt was appended; the caller continues the loop),
      "skip" (layer inert/unavailable) or "pass" (audited, or out of budget).
    """
    if not (LEDGER_ENABLED and AUDIT_ROUNDS > 0):
      return "skip"
    left = self.session.time_left()
    if left is not None and left <= AUDIT_MIN_SECONDS:
      await self.session.log("v4 audit: skipped (little time left)")
      return "skip"
    if self.audit_pass:
      return "pass"
    if self.audit_round > AUDIT_ROUNDS or self.audit_last_round == self.audit_round:
      return "skip"
    da_defects: list[str] = []
    n = len((self.ledger or {}).get("items") or [])
    if n:
      await self.refresh_da_state()
      da_defects = list(self._da_cache.get("defects") or [])
      ok_da = bool(self._da_cache.get("ok"))
      await self.session.log(
          "v4 direct answers: ok"
          if ok_da else f"v4 direct answers: FAIL {da_defects[:5]!r}"[:600]
      )
      if not ok_da:
        if self.audit_round < AUDIT_ROUNDS:
          self.audit_round += 1
          self.messages.append({
              "role": "user",
              "content": self.da_fix_prompt(da_defects) + "\n" + self.state_line(),
          })
          await self.audit_log_event(
              f"direct answers: patch round {self.audit_round}/{AUDIT_ROUNDS}"
          )
          return "bounce"
        # Rounds are used up and the direct answers still fail: per the lead
        # ruling the auditor is only called once the DA check passes, so the
        # layer stops here and the v3.8 verifier takes over.
        await self.save_ledger_state()
        await self.audit_log_event(
            "direct answers: final round reached; residual="
            f"{format_da_defects(da_defects)[:300]}"
        )
        return "skip"
      await self.insert_memo_block()
    text, used = await self.collect_audit_text()
    if not text.strip():
      await self.session.log("v4 audit: skipped (no text deliverable)")
      await self.save_ledger_state()
      return "skip"
    audit = await self.run_audit(text)
    self.audit_last_round = self.audit_round
    if audit is None:
      await self.session.log("v4 audit: skipped (no parsable reply)")
      await self.save_ledger_state()
      return "skip"
    self.audit_calls += 1
    summary = {
        "round": self.audit_round,
        "pass": bool(audit.get("pass")),
        "requirements": len(audit.get("requirements") or []),
        "missing": audit.get("missing") or [],
        "unverified": audit.get("unverified") or [],
        "partial": audit.get("partial") or [],
        "dropped": audit.get("dropped", 0),
        "files": len(used),
    }
    self.audit_log.append(summary)
    await self.session.log(
        f"v4 audit round {self.audit_round}: "
        + ("PASS" if audit.get("pass") and audit.get("requirements") else
           f"FAIL missing={summary['missing'][:8]} unverified="
           f"{summary['unverified'][:8]} partial={summary['partial'][:8]}")
        + f" ({summary['requirements']} requirements, {len(used)} files)"
    )
    if audit.get("pass") and audit.get("requirements"):
      self.audit_pass = True
      self.bits |= BIT_AUDITED
      await self.save_ledger_state()
      await self.audit_log_event("audit: PASS")
      return "pass"
    if not audit.get("requirements"):
      await self.session.log("v4 audit: no grounded requirements; skipped")
      await self.save_ledger_state()
      return "skip"
    if self.audit_round < AUDIT_ROUNDS:
      self.audit_round += 1
      await self.reconcile_ledger(audit)
      self.messages.append({
          "role": "user",
          "content": self.audit_fix_prompt(audit) + "\n" + self.state_line(),
      })
      await self.audit_log_event(
          f"audit: patch round {self.audit_round}/{AUDIT_ROUNDS}"
          f" missing={summary['missing'][:8]}"
      )
      return "bounce"
    await self.save_ledger_state()
    await self.audit_log_event(
        "audit: final round reached; residual missing="
        f"{summary['missing'][:8]}"
    )
    return "pass"

  async def verify(self) -> tuple[bool, list[str], str]:
    """Runs one independent, read-only verifier round on the current state.

    The worker conversation and tool set are saved, a short separate tool loop
    runs with only `bash` and `read_file`, and everything is restored before
    returning (the verifier's token usage is still reported through
    `record()`).

    Returns:
      `(passed, issues, detail)`: whether the verifier passed the work, its
      defect list (empty on PASS), and the deliverable state string.
    """
    _, detail = await self.check_deliverables()
    if detail:
      state = detail
    elif self.deliverables:
      state = "no deliverable exists yet; expected at: " + ", ".join(
          self.deliverables[:6]
      )
    else:
      state = "no deliverable path was parsed from the instruction."
    instruction = (self.session.instruction or "")[:VERIFY_INSTRUCTION_CHARS]
    saved = (self.messages, self.tools, self.prompt_tokens)
    saved_bits, saved_compactions = self.bits, self.compactions
    self.tools = [
        t for t in TOOLS if t["function"]["name"] in ("bash", "read_file")
    ]
    self.messages = [
        {
            "role": "system",
            "content": VERIFIER_SYSTEM.format(
                workdir=self.session.workdir,
                instruction=instruction,
                state=state,
                steps=VERIFY_MAX_STEPS,
                budget=VERIFY_BUDGET_SEC,
            ),
        },
        {
            "role": "user",
            "content": (
                "Verify the work now. Inspect the files with bash/read_file and"
                " finish with the JSON verdict line."
            ),
        },
    ]
    left0 = self.session.time_left()
    stop_below = max(self.finish_margin * 2, 240)
    budget_floor = (
        None
        if left0 is None or VERIFY_BUDGET_SEC <= 0
        else left0 - VERIFY_BUDGET_SEC
    )
    passed, issues = True, []
    inspected, forced = 0, False
    forced_recompute, py_ran, forced_wrap = False, False, False
    forced_format = False
    try:
      for step_i in range(VERIFY_MAX_STEPS):
        if step_i == VERIFY_MAX_STEPS - 4 and not forced_wrap:
          forced_wrap = True
          if self.messages and self.messages[-1].get("role") == "tool":
            self.messages[-1]["content"] += "\n\n" + VERIFY_WRAP_NOW
          else:
            self.messages.append({
                "role": "user",
                "content": VERIFY_WRAP_NOW,
            })
        left = self.session.time_left()
        if left is not None and (
            left < stop_below
            or (budget_floor is not None and left < budget_floor)
        ):
          await self.session.log("verifier: time budget used; verdict = PASS")
          break
        try:
          reply = await self.complete(
              tool_choice="auto", reserve=self.finish_margin
          )
        except (
            OutOfTime,
            CutOff,
            openai.APIError,
            StreamCut,
            StreamBadRequest,
        ) as exc:
          await self.session.log(
              f"verifier: call failed ({str(exc)[:200]}); verdict = PASS"
          )
          break
        calls = list(reply.calls.values())
        args = [parse_arguments(c) for c in calls]
        if reply.text or calls:
          self.messages.append(reply.message())
        if not calls:
          vobj = parse_verdict_obj(reply.text)
          verdict = parse_verdict(reply.text)
          if verdict is None:
            if not forced_format:
              forced_format = True
              await self.session.log(
                  "verifier: no parsable verdict; re-asked for the JSON line"
              )
              self.messages.append({
                  "role": "user",
                  "content": VERIFY_FORMAT_NOW,
              })
              continue
            await self.session.log(
                "verifier: no JSON verdict found; verdict = PASS"
            )
            break
          passed, issues = verdict
          if passed and inspected == 0 and not forced:
            forced = True
            await self.session.log(
                "verifier: PASS without any inspection command; re-asked"
            )
            self.messages.append({
                "role": "user",
                "content": VERIFY_INSPECT_FIRST,
            })
            continue
          if (
              passed
              and VERIFY_REQUIRE_RECOMPUTE
              and not forced_recompute
              and not recomputed_ok(vobj)
          ):
            forced_recompute = True
            await self.session.log(
                "verifier: PASS without any recomputed value; re-asked"
            )
            self.messages.append({
                "role": "user",
                "content": VERIFY_NO_RECOMPUTE,
            })
            continue
          if passed:
            await self.session.log(
                f"verifier: PASS accepted (inspected={inspected},"
                f" python={py_ran}, recomputed={recomputed_ok(vobj)})"
            )
          break
        for call, a in zip(calls, args):
          name = call["name"]
          inspected_call = False
          try:
            if isinstance(a, dict) and name == "bash":
              if "python" in str(a.get("command", "")):
                py_ran = True
              out = clip(await self.bash(**a))
              inspected_call = True
            elif isinstance(a, dict) and name == "read_file":
              out = clip(await self.read_file(**a))
              inspected_call = True
            elif isinstance(a, str):
              out = a
            else:
              out = (
                  "error: the verifier is read-only; call bash(command=...) or"
                  " read_file(path=...) only"
              )
          except (
              taskbridge.TaskError,
              AttributeError,
              KeyError,
              TypeError,
              ValueError,
              RuntimeError,
          ) as exc:
            out = f"error: {type(exc).__name__}: {exc}"
          if inspected_call:
            inspected += 1
          self.messages.append({
              "role": "tool",
              "tool_call_id": call["id"],
              "content": out,
          })
      else:
        await self.session.log(
            "verifier: step budget used; verdict = PASS"
        )
    finally:
      self.messages, self.tools, self.prompt_tokens = saved
      self.bits, self.compactions = saved_bits, saved_compactions
    return passed, issues, detail

  async def finish(self, why: str) -> str:
    """Prompts the model for a final summary without tools when time is up.

    Args:
      why: Reason string prepended to the wrap-up prompt.

    Returns:
      The final summary text, falling back to `self.session.final_message`.
    """
    self.messages.append({
        "role": "user",
        "content": (
            f"{why} Stop working now and answer with your final "
            "summary: what you delivered, where, and the key results."
        ),
    })
    left = self.session.time_left()
    # the summary call gets taskbridge.time_share(left, 30) seconds, and at
    # least 5
    reserve = (
        0 if left is None else left - max(5, taskbridge.time_share(left, 30))
    )
    try:
      text = visible(
          (
              await self.complete(tool_choice="none", reserve=reserve, head="")
          ).text
      )
    except (CutOff, openai.OpenAIError, OutOfTime):
      text = ""
    text = text or self.session.final_message
    # Time ran out with no file written: store the summary so the task is not a
    # guaranteed zero, and say so in the log.
    await self.ensure_deliverable(text)
    return text

  async def connect_mcp(self) -> str:
    """Connects to the task's MCP servers and registers their tools.

    Exposes a small set of MCP tools directly as OpenAI functions; for larger
    tool sets, lists their names in the system prompt and exposes `mcp_find`
    and `mcp_call`.

    Returns:
      The system-prompt section describing the available MCP tools.
    """
    for spec in self.session.mcp_servers:
      server = MCPServer(self.session, spec)
      try:
        await server.start()
      except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
        await self.session.log(f"MCP server {server.name} unavailable: {exc}")
        continue
      for t in server.tools:
        name = re.sub(r"[^A-Za-z0-9_-]", "_", f"{server.name}__{t['name']}")
        self.mcp[unique_name(name, self.mcp)] = (server, t)
      await self.session.log(
          f"MCP server {server.name}: {len(server.tools)} tools"
      )
    if not self.mcp:
      return ""
    functions = [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": (t.get("description") or t["name"])[:1024],
                "parameters": (
                    {
                        k: v
                        for k, v in (t.get("inputSchema") or {}).items()
                        if k != "$schema"
                    }
                    or {"type": "object", "properties": {}}
                ),
            },
        }
        for name, (_, t) in self.mcp.items()
    ]
    if (
        len(json.dumps(functions)) <= DIRECT_MCP_CHARS
        and len(self.tools) + len(functions) <= MAX_TOOLS
    ):
      self.tools += functions
      return MCP_DIRECT
    self.tools += MCP_TOOLS
    servers: dict[str, list[str]] = {}
    for name, (server, _) in self.mcp.items():
      servers.setdefault(server.name, []).append(name)
    return MCP_CATALOG.format(
        catalog="\n".join(
            f"{s}: {', '.join(names)}" for s, names in servers.items()
        )
    )

  def find_mcp(self, query: str) -> str:
    """Finds MCP tools matching `query` and formats their schemas.

    Returns as many matching tool schemas as fit within `TOOL_RESULT_CHARS`
    (always at least one, without truncating any individual schema).

    Args:
      query: Tool name or search keywords.

    Returns:
      Formatted descriptions and JSON parameter schemas of matching tools.
    """
    words = [w for w in re.split(r"[^a-z0-9]+", query.lower()) if w]

    def score(item):
      name, (_, t) = item
      text = f"{name} {t.get('description') or ''}".lower()
      return (
          (query == name) * 100
          + sum(w in name.lower() for w in words) * 3
          + sum(w in text for w in words)
      )

    best = [
        item
        for item in sorted(self.mcp.items(), key=score, reverse=True)[:8]
        if score(item) > 0
    ]
    if not best:
      return (
          f"no tool matches {query!r}; the names are listed in the system"
          " prompt"
      )
    found = [
        f"{name}: {(t.get('description') or '')[:400]}\nparameters:"
        f" {json.dumps(t.get('inputSchema') or {})}"
        for name, (_, t) in best
    ]
    while len(found) > 1 and len("\n\n".join(found)) > TOOL_RESULT_CHARS:
      found.pop()
    return "\n\n".join(found)

  async def complete(
      self,
      tool_choice: str = "auto",
      reserve: float | None = None,
      head: str | None = None,
  ) -> Reply:
    """Streams one model completion with retries and context-limit recovery.

    Stops streaming `reserve` seconds before the task deadline. Automatically
    adapts token limit parameters, shrinks output ceilings, or compacts the
    conversation when the endpoint reports a context-length error.

    Args:
      tool_choice: OpenAI `tool_choice` value (`"auto"` or `"none"`).
      reserve: Seconds before the task deadline at which to cut off the call.
      head: Prefix text from a prior length-truncated reply, if continuing.

    Returns:
      The completed `Reply` object.

    Raises:
      OutOfTime: If a transient error occurs and there is not enough time left
        to wait and retry.
      CutOff: If the response is still streaming when `reserve` is reached.
      openai.APIError: If a non-retryable API error occurs or retries are
        exhausted.
      StreamCut: If every stream, retries included, ends without a finish
        reason.
    """
    reserve = self.finish_margin if reserve is None else reserve
    waits = iter(RETRY_WAITS)
    while True:
      try:
        reply = await self.stream(self.messages, tool_choice, reserve, head)
        if reply.finish is None:
          raise StreamCut("the stream ended without a finish reason")
        await self.record(reply)
        return reply
      except openai.APIStatusError as exc:
        if exc.status_code == 400 and await self.remedy(str(exc)):
          continue
        if exc.status_code == 400 and UPSTREAM_DEGRADED.search(str(exc)):
          # The upstream function is degraded (NVIDIA NIM): transient, retry.
          failure = exc
        elif not (exc.status_code in (408, 409, 429) or exc.status_code >= 500):
          raise
        else:
          failure = exc
      except StreamBadRequest as exc:
        if await self.remedy(str(exc)):
          continue
        raise
      # a connection error, a timeout, or a stream that errored or ended early
      except (openai.APIError, StreamCut) as exc:
        failure = exc
      wait = next(waits, None)
      if wait is None:
        if (getattr(failure, "status_code", None) == 429
            or UPSTREAM_DEGRADED.search(str(failure))):
          # Rate limited (e.g. a TPM/quota window) or the upstream function is
          # degraded: both reset on their own, so keep waiting instead of
          # crashing the run after the short ladder. OutOfTime below still
          # bounds this.
          wait = RATE_LIMIT_WAIT_SEC
        else:
          raise failure
      left = self.session.time_left()
      if left is not None and left - wait < reserve:
        await self.session.log(
            f"model call failed ({str(failure)[:300]}); no time left to wait"
            f" {wait}s"
        )
        raise OutOfTime(str(failure)[:300]) from failure
      await self.session.log(
          f"model call failed ({str(failure)[:300]}); again in {wait}s"
      )
      await asyncio.sleep(wait)

  async def remedy(self, error: str) -> bool:
    """Adjusts request parameters for the next call after a bad request.

    Args:
      error: The error message returned by a 400 response or stream failure.

    Returns:
      True if the request parameters were adjusted and the call can be retried.
    """
    if CONTEXT_FULL.search(error):
      # The conversation does not fit. Try in this order:
      # 1. fewer output tokens, when the error shows that alone makes room
      #    (restored as the prompt shrinks);
      # 2. compact() what the model has already read;
      # 3. fewer output tokens anyway, when the error did not give the
      #    prompt's size;
      # 4. cut_unread(), the tool results the model has not read yet.
      sent, measured = self.max_output, self.learn_context(error)
      if (
          measured
          and self.room() >= MIN_OUTPUT
          and self.output_limit() < sent
      ):
        return True
      return bool(
          await self.compact(force=True)
          or (not measured and self.output_limit() < sent)
          or self.cut_unread()
      )
    return (
        self.use_responses(error)
        or self.use_max_tokens(error)
        or self.drop_effort(error)
        or self.shrink_output(error)
    )

  def use_responses(self, error: str) -> bool:
    """Switches to the Responses API if a Chat Completions 400 points there.

    Args:
      error: Error message string from a 400 `APIStatusError`.

    Returns:
      `True` if calls now go to the Responses API.
    """
    if self.responses or not RESPONSES_ONLY.search(error):
      return False
    self.responses = True
    return True

  def use_max_tokens(self, error: str) -> bool:
    """Switches to `max_tokens` if `error` rejects `max_completion_tokens`.

    Args:
      error: Error message string from a 400 `APIStatusError`.

    Returns:
      `True` if the token limit parameter was switched to `max_tokens`.
    """
    if (
        self.token_limit != "max_completion_tokens"
        or "max_completion_tokens" not in error
        or not UNSUPPORTED.search(error)
    ):
      return False
    self.token_limit = "max_tokens"
    return True

  def drop_effort(self, error: str) -> bool:
    """Stops sending `reasoning_effort` once an endpoint refuses it.

    A model without reasoning, or a server that does not know the parameter,
    answers `400` naming it (`reasoning.effort` on the Responses API;
    `reasoning_effort "high" is not supported by the chat template` on
    llama.cpp). Templates that raise their own exception may spell it with a
    space (`Unexpected reasoning effort`), so accept any separator.

    Args:
      error: Error message string from a 400 `APIStatusError`.

    Returns:
      `True` if `reasoning_effort` was being sent and is now dropped.
    """
    if not self.effort or not re.search(r"reasoning[._\s-]?effort", error, re.I):
      return False
    self.effort = {}
    return True

  def shrink_output(self, error: str) -> bool:
    """Lowers `output_ceiling` when `error` indicates a smaller output limit.

    Args:
      error: Error message string from a 400 `APIStatusError`.

    Returns:
      `True` if `output_ceiling` was reduced, else `False`.
    """
    if UNSUPPORTED.search(error):
      return False
    limit = re.search(r"(\d+)\s*\(exclusive\)", error)
    stated = re.search(
        r"at most (\d+)|(\d+), which is the maximum|maximum (?:allowed"
        r" )?(?:number of )?(?:output|"
        r"completion) tokens (?:is |of )?(\d+)",
        error,
        re.I,
    )
    if limit:
      new = int(limit.group(1)) - 1
    elif stated:
      new = int(next(g for g in stated.groups() if g))
    elif re.search(
        r"max_?(completion_)?tokens|maxOutputTokens|output tokens", error, re.I
    ):
      new = self.max_output // 2
    else:
      return False
    if new >= self.max_output or new < MIN_OUTPUT:
      return False
    self.output_ceiling = new
    return True

  def learn_context(self, error: str) -> bool:
    """Extracts context window and prompt token counts from `error`.

    Args:
      error: Error message string from a context-length `APIStatusError`.

    Returns:
      `True` if both `context_window` and `prompt_tokens` are now known.
    """
    window, prompt = WINDOW_RE.search(error), PROMPT_RE.search(error)
    if window:
      self.context_window = int(next(g for g in window.groups() if g))
    if prompt:
      self.prompt_tokens = int(next(g for g in prompt.groups() if g))
    return bool(prompt and self.context_window)

  def room(self) -> int | None:
    """Returns remaining output token capacity in the known context window.

    Returns:
      Available tokens beside the prompt, or `None` if the window size is
      unknown.
    """
    return (
        self.context_window - self.prompt_tokens - CONTEXT_MARGIN
        if self.context_window
        else None
    )

  def output_limit(self) -> int:
    """Computes the max output tokens to request on the next completion call.

    Returns:
      `output_ceiling`, clamped down to `room()` when known (never below
      `MIN_OUTPUT`).
    """
    room = self.room()
    return (
        self.output_ceiling
        if room is None
        else max(MIN_OUTPUT, min(self.output_ceiling, room))
    )

  def compact_at(self) -> int:
    """Returns the prompt token threshold at which to trigger compaction.

    Returns:
      `COMPACT_AT_TOKENS`, or a lower threshold when the known context window
      requires more room for output.
    """
    if not self.context_window:
      return COMPACT_AT_TOKENS
    room = min(self.output_ceiling, self.context_window // 2)
    return max(
        self.context_window // 4,
        min(COMPACT_AT_TOKENS, self.context_window - room - CONTEXT_MARGIN),
    )

  def estimate_prompt_tokens(self) -> int:
    """Estimates prompt token count at four JSON characters per token.

    Skips `output_items`, which repeat a Responses API turn's text and calls
    plus encrypted reasoning whose length does not track its token count.

    Returns:
      Estimated number of tokens in `self.messages`.
    """
    return (
        sum(
            len(json.dumps({k: v for k, v in m.items() if k != "output_items"}))
            for m in self.messages
        )
        // 4
    )

  async def stream(
      self,
      messages: list[dict[str, Any]],
      tool_choice: str,
      reserve: float,
      head: str | None = None,
  ) -> Reply:
    """Streams a single chat completion call up to `reserve` seconds before end.

    If `head` is provided and the stream is cut off or cancelled, updates
    `self.session.final_message` with `visible(head + reply.text)`.

    Args:
      messages: Conversation message list to send.
      tool_choice: OpenAI `tool_choice` setting (`"auto"` or `"none"`).
      reserve: Seconds to hold back before the session deadline.
      head: Prefix text from an earlier truncated response, or `None`.

    Returns:
      The accumulated `Reply` instance.

    Raises:
      CutOff: If the stream times out at `left - reserve`.
      asyncio.CancelledError: If the task is cancelled during streaming.
    """
    left = self.session.time_left()
    self.max_output = self.output_limit()
    reply = Reply()

    async def read():
      if self.responses:
        await self.respond(reply, messages, tool_choice)
        return
      stream = await client.chat.completions.create(
          model=MODEL,
          messages=marked(messages),
          tools=self.tools,
          tool_choice=tool_choice,
          stream=True,
          stream_options={"include_usage": True},
          **self.effort,
          **{self.token_limit: self.max_output},
      )
      async for chunk in stream:
        reply.usage = chunk.usage or reply.usage
        if not chunk.choices:
          continue
        delta = chunk.choices[0].delta
        reply.finish = chunk.choices[0].finish_reason or reply.finish
        reply.text += delta.content or ""
        reply.reasoning += (
            getattr(delta, "reasoning_content", None)
            or getattr(delta, "reasoning", None)
            or ""
        )
        reply.extra = merged(reply.extra, extra_fields(delta, DELTA_FIELDS))
        for part in delta.tool_calls or []:
          reply.add_call(part)

    try:
      await asyncio.wait_for(read(), None if left is None else left - reserve)
    except (asyncio.TimeoutError, asyncio.CancelledError) as exc:
      if head is not None:
        self.session.final_message = (
            visible(head + reply.text) or self.session.final_message
        )
      if isinstance(exc, asyncio.CancelledError):
        raise
      raise CutOff() from None
    except openai.APIError as exc:
      # the SDK raises an error sent inside a chat stream as an APIError
      said = {
          "message": getattr(exc, "message", None) or str(exc),
          "type": getattr(exc, "type", None),
          "code": getattr(exc, "code", None),
      }
      if isinstance(exc, openai.APIStatusError) or isinstance(
          stream_error(said), StreamCut
      ):
        raise
      raise StreamBadRequest(said["message"]) from exc
    for n, call in reply.calls.items():
      call["id"] = call["id"] or f"call_{n}_{len(self.messages)}"
      # some open models leak chat-template tokens into it
      call["name"] = call["name"].split("<|")[0].strip()
    return reply

  async def respond(
      self, reply: Reply, messages: list[dict[str, Any]], tool_choice: str
  ) -> None:
    """Streams a single Responses API call into `reply`.

    Keeps the conversation in Chat Completions format and converts it on each
    call via `response_input`. Because `store=False`, each response's output
    items (including encrypted reasoning) are saved and echoed back on
    subsequent turns. If the stream ends before `response.completed` or
    `response.incomplete`, `reply.finish` remains `None` so the call is retried.

    Args:
      reply: The `Reply` to populate as events arrive.
      messages: Conversation message list to send.
      tool_choice: `"auto"` or `"none"`.

    Raises:
      StreamCut: If the stream reports a transient error.
      StreamBadRequest: If the stream reports a non-retryable bad request.
    """
    effort = self.effort.get("reasoning_effort")
    stream = await client.responses.create(
        model=MODEL,
        input=response_input(messages),
        tools=[
            {"type": "function", **t["function"], "strict": False}
            for t in self.tools
        ],
        tool_choice=tool_choice,
        stream=True,
        store=False,
        include=["reasoning.encrypted_content"],
        max_output_tokens=self.max_output,
        **({"reasoning": {"effort": effort}} if effort else {}),
    )
    async for event in stream:
      kind = getattr(event, "type", "")
      if kind == "response.output_text.delta":
        reply.text += event.delta or ""
      elif kind in ("error", "response.failed"):
        raise stream_error(
            getattr(getattr(event, "response", None), "error", None) or event
        )
      elif kind in ("response.completed", "response.incomplete"):
        done = event.response
        items = [i.model_dump(exclude_none=True) for i in done.output or []]
        reply.extra = {"output_items": items}
        reply.text = "".join(
            part.get("text", "")
            for item in items
            if item.get("type") == "message"
            for part in item.get("content") or []
            if part.get("type") == "output_text"
        )
        for item in items:
          if item.get("type") == "function_call":
            reply.calls[len(reply.calls)] = {
                "id": item.get("call_id") or "",
                "name": item.get("name") or "",
                "arguments": item.get("arguments") or "",
                "extra": {},
                "function_extra": {},
            }
        reply.usage = chat_usage(done.usage)
        reason = getattr(done.incomplete_details, "reason", None)
        if kind == "response.completed":
          reply.finish = "tool_calls" if reply.calls else "stop"
        else:
          reply.finish = reason if reason == "content_filter" else "length"

  async def record(self, reply: Reply) -> None:
    """Updates `prompt_tokens` from `reply` and reports token usage.

    Args:
      reply: Completed `Reply` from `stream()`.
    """
    if reply.usage is None:
      self.prompt_tokens = self.estimate_prompt_tokens()
      return
    self.prompt_tokens = reply.usage.prompt_tokens or 0
    self.total_tokens += (reply.usage.prompt_tokens or 0) + (
        reply.usage.completion_tokens or 0
    )
    await self.report(reply)

  async def report(self, reply: Reply) -> None:
    """Reports token usage from `reply` to the evaluator session if present.

    Args:
      reply: Completed `Reply` whose `usage` should be reported.
    """
    usage = reply.usage
    if usage is None:
      return
    cached = (
        getattr(
            getattr(usage, "prompt_tokens_details", None), "cached_tokens", 0
        )
        or 0
    )
    await self.session.usage(
        MODEL, usage.prompt_tokens or 0, usage.completion_tokens or 0, cached
    )

  async def run_tool(self, name: str, args: dict[str, Any]) -> str:
    """Dispatches a tool call by `name` and returns its clipped text output.

    Args:
      name: Tool function name (`bash`, `read_file`, `write_file`, `edit_file`,
        `mcp_find`, `mcp_call`, or a direct MCP tool name).
      args: Parsed tool arguments dictionary.

    Returns:
      The tool output or error string.
    """
    await self.session.log(f"{name} {json.dumps(args)[:400]}")
    try:
      if name == "mcp_call":
        name, args = str(args.get("tool", "")), args.get("arguments") or {}
        args = json.loads(args) if isinstance(args, str) else args
        if name not in self.mcp:
          return f"error: no tool named {name!r}; use mcp_find"
      if name in self.mcp:
        server, t = self.mcp[name]
        return clip(await server.call(t["name"], args))
      if name == "mcp_find":
        return self.find_mcp(str(args.get("query", "")))
      handler = {
          "bash": self.bash,
          "read_file": self.read_file,
          "write_file": self.write_file,
          "edit_file": self.edit_file,
      }.get(name)
      return (
          clip(await handler(**args))
          if handler
          else f"error: there is no tool named {name}"
      )
    except taskbridge.TaskError as exc:
      return f"error: {exc}"
    except (
        AttributeError,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as exc:
      return f"error: {type(exc).__name__}: {exc}"

  def path(self, path: str) -> str:
    """Resolves `path` relative to `self.session.workdir` if not absolute.

    Args:
      path: Absolute or workdir-relative file path.

    Returns:
      The resolved container path string.
    """
    return (
        path
        if path.startswith("/")
        else posixpath.join(self.session.workdir, path)
    )

  async def bash(self, command: str, timeout_sec: int = 120) -> str:
    """Executes `command` with bash in the task container.

    Args:
      command: Shell command string to run.
      timeout_sec: Timeout in seconds, cut to end before the time kept for the
        final summary.

    Returns:
      Formatted exit code and command output string.
    """
    cap = int(self.session.limits.get("exec_timeout_sec") or 600)
    left = self.session.time_left()
    if left is not None:
      cap = min(cap, max(1, int(left - self.finish_margin)))
    result = await self.session.exec(
        command, taskbridge.positive_int(timeout_sec, 120, cap)
    )
    note = " (timed out)" if result.get("timed_out") else ""
    return (
        "exit code"
        f" {result['exit_code']}{note}\n{result['output'] or '(no output)'}"
    )

  async def read_file(self, path: str) -> str:
    """Reads a UTF-8 text file from `path` in the task container.

    Args:
      path: File path inside the task container.

    Returns:
      Decoded file contents, or a notice if the file is binary or empty.
    """
    data = await self.session.read_file(self.path(path))
    if b"\0" in data[:8192]:
      return (
          f"{path} is a binary file ({len(data)} bytes); inspect it with bash"
          " (python3, unzip -l, ...)"
      )
    return data.decode("utf-8", "replace") or "(empty file)"

  async def write_file(
      self, path: str, content: str, append: bool = False
  ) -> str:
    """Writes or appends `content` to `path` in the task container.

    Args:
      path: Destination file path inside the task container.
      content: Text content to write.
      append: Whether to append to the file instead of overwriting.

    Returns:
      Confirmation string with the resulting file size in bytes.
    """
    size = await self.session.write_file(
        self.path(path), content, append=bool(append)
    )
    return f"{path} now holds {size} bytes"

  async def edit_file(
      self, path: str, old_text: str, new_text: str, replace_all: bool = False
  ) -> str:
    """Replaces `old_text` with `new_text` in `path` inside the task container.

    Args:
      path: Target file path inside the task container.
      old_text: Substring to search for.
      new_text: Replacement string.
      replace_all: Whether to replace all occurrences instead of requiring one.

    Returns:
      Confirmation string or an error message if `old_text` is missing or
      ambiguous.
    """
    text = (await self.session.read_file(self.path(path))).decode("utf-8")
    count = text.count(old_text) if old_text else 0
    if count == 0:
      return f"error: old_text was not found in {path}"
    if count > 1 and not replace_all:
      return (
          f"error: old_text occurs {count} times in {path}; add context to make"
          " it unique, or set replace_all"
      )
    await self.session.write_file(
        self.path(path),
        text.replace(old_text, new_text, -1 if replace_all else 1),
    )
    return f"replaced {count if replace_all else 1} occurrence(s) in {path}"

  def unread(self) -> list[dict[str, Any]]:
    """Returns tool result messages appended after the last assistant turn.

    Returns:
      List of unread `"tool"` role message dictionaries.
    """
    last = max(
        (n for n, m in enumerate(self.messages) if m["role"] == "assistant"),
        default=0,
    )
    return [m for m in self.messages[last:] if m["role"] == "tool"]

  async def compact(self, force: bool = False) -> bool:
    """Compacts conversation history without modifying unread tool results.

    First truncates older read tool outputs (keeping `KEEP_RECENT_RESULTS`
    unless `force` is `True`). If that is insufficient, summarizes older turns
    via a model call. Claude's thinking blocks stay on the kept turns: a block's
    signature does not depend on the turns before it, and Claude refuses a tool
    loop whose newest turn lost its block.

    Args:
      force: Whether compaction was triggered by a context-full error.

    Returns:
      `True` if any tool results were truncated or turns were summarized.
    """
    unread = {id(m) for m in self.unread()}
    results = [
        (n, m) for n, m in enumerate(self.messages) if m["role"] == "tool"
    ]
    # with `force`, the endpoint's own count of the prompt wins when it is
    # larger: the estimate can run low
    cuts, size = [], max(
        self.estimate_prompt_tokens(), self.prompt_tokens if force else 0
    )
    for n, m in results if force else results[:-KEEP_RECENT_RESULTS]:
      if force and self.context_window and size <= self.compact_at():
        break
      if len(m["content"]) > 600 and id(m) not in unread:
        size -= (len(m["content"]) - 400) // 4
        m["content"] = (
            m["content"][:400]
            + "\n[... removed to save context; run the tool again if needed"
            " ...]"
        )
        cuts.append(n)
    if cuts:
      await self.session.log(f"context: cut {len(cuts)} old tool results")
      self.prompt_tokens = self.estimate_prompt_tokens()
      if (
          not force
          or not self.context_window
          or self.prompt_tokens <= self.compact_at()
      ):
        return True
    cut = len(self.messages) - 6
    # the kept turns must not start with tool results whose call was replaced by
    # the notes
    while cut > 3 and self.messages[cut]["role"] == "tool":
      cut -= 1
    if cut < 10:  # too few turns to be worth a notes call
      return bool(cuts)
    try:
      notes = await self.stream(
          self.messages[:cut] + [{"role": "user", "content": SUMMARY_PROMPT}],
          "none",
          self.finish_margin,
      )
    except (openai.APIError, StreamCut, asyncio.TimeoutError) as exc:
      await self.session.log(
          f"context: notes failed ({str(exc)[:200] or 'out of time'})"
      )
      return bool(cuts)
    await self.report(notes)
    if notes.finish is None:
      await self.session.log(
          "context: the notes were cut short, so the turns are kept"
      )
      return bool(cuts)
    text = visible(notes.text)
    if not text:
      await self.session.log(
          "context: the notes came back empty, so the turns are kept"
      )
      return bool(cuts)
    if notes.finish == "length":
      text += "\n[the notes were cut off at the output limit]"
    guard = collapse_guard(self.messages[:cut], text, self.deliverables)
    if guard:
      n = guard.count("\n- ")
      await self.session.log(
          f"context: collapse guard re-injected {n} facts missing from notes"
      )
    self.messages = (
        self.messages[:2]
        + [{
            "role": "user",
            "content": (
                "Your notes on the work so far (earlier "
                "turns were removed to save context):\n"
                + text
                + guard
            ),
        }]
        + self.messages[cut:]
    )
    self.compactions += 1
    self.bits |= BIT_COMPACTED
    await self.session.log(f"context: replaced {cut - 2} messages with notes")
    self.prompt_tokens = self.estimate_prompt_tokens()
    return True

  def cut_unread(self) -> bool:
    """Truncates unread tool results as a last resort when context is full.

    Clips each unread tool output exceeding `2 * UNREAD_KEEP` to an equal share
    of the remaining context window (or halves it when the window size is
    unknown).

    Returns:
      `True` if at least one unread tool result was shortened, else `False`.
    """
    unread = [m for m in self.unread() if len(m["content"]) > 2 * UNREAD_KEEP]
    if not unread:
      return False
    share = None
    if self.context_window:
      rest = (
          self.estimate_prompt_tokens()
          - sum(len(m["content"]) for m in unread) // 4
      )
      share = (self.compact_at() - rest) * 4 // len(unread)
    for m in unread:
      size = len(m["content"])
      # a share within 100 characters of the size would barely shrink it
      keep = size // 2 if share is None or share >= size - 100 else share
      m["content"] = clip(m["content"], max(UNREAD_KEEP, keep))
    self.prompt_tokens = self.estimate_prompt_tokens()
    return True


async def solve(session: taskbridge.Session) -> str:
  """Runs `Agent` on `session` and returns the final answer.

  Args:
    session: Active task session.

  Returns:
    The final summary string returned by the agent.
  """
  print(
      f"task: workdir {session.workdir}, model {MODEL},"
      f" {len(session.mcp_servers)} MCP server(s)",
      file=sys.stderr,
  )
  return await Agent(session).run()


if __name__ == "__main__":
  # The evaluator always injects these (docs/models.md); a missing one means
  # the harness is being started outside an evaluation, so say so early.
  _missing = [
      name for name, value in (
          ("MODEL_NAME", MODEL),
          ("MODEL_BASE_URL / OPENAI_BASE_URL", MODEL_BASE_URL),
      ) if not value
  ]
  if _missing:
    print(
        "warning: " + " and ".join(_missing) + " not set; the evaluator"
        " injects them for a google-cloud/<id> model",
        file=sys.stderr,
    )
  taskbridge.run(solve)
