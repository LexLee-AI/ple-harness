"""Pins the MCP section of the system prompt.

A 3B stand-in once wrote the tool name (`apps__secret_word`) into the
deliverable instead of calling the tool and copying the returned word. The
official smoke instruction is explicit ("Call it, then create a file ... whose
entire content is the single word the tool returns"), so the root cause is
model weakness — but the harness prompt is the only place that can remind a
weak model of the contract, so the four rules below are pinned here.

Run: no_proxy=127.0.0.1,localhost python tests/test_mcp_prompt.py
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import serve  # pylint: disable=g-import-not-at-top

FAILED = []


def check(name, cond, detail=""):
  if cond:
    print(f"ok   {name}")
  else:
    print(f"FAIL {name} {detail}")
    FAILED.append(name)


def main():
  direct, catalog = serve.MCP_DIRECT, serve.MCP_CATALOG

  for label, text in (("direct", direct), ("catalog", catalog)):
    check(f"{label}: names a function is a name not a value",
          "never a value" in text.lower())
    check(f"{label}: call the tool then write what it returned",
          "call the" in text.lower() and "returned text into the deliverable" in text.lower())
    check(f"{label}: forbids writing a tool name / schema / placeholder",
          all(w in text.lower() for w in ("tool name", "schema", "placeholder")))
    check(f"{label}: requires a read-back check",
          "read the file back" in text.lower() and "confirm it holds" in text.lower())
    check(f"{label}: no stale one-liner only", len(text) > 300)

  check("direct: keeps the function-name hint for the model",
        "<server>__<tool>" in direct and "apps__secret_word" in direct)
  check("catalog: keeps mcp_find/mcp_call routing",
        "mcp_find" in catalog and "mcp_call" in catalog)
  check("catalog: still has its {catalog} slot",
        "{catalog}" in catalog)

  # The catalog is formatted with .format(catalog=...): any other brace would
  # raise KeyError at connect time on tasks with many MCP tools.
  try:
    serve.MCP_CATALOG.format(catalog="apps: a, b")
    ok = True
    err = ""
  except Exception as exc:  # pylint: disable=broad-except
    ok, err = False, repr(exc)
  check("catalog: formats with only the catalog slot", ok, err)

  # The MCP section is injected through SYSTEM's {mcp} slot; a stray brace in
  # it would break SYSTEM.format in Agent.run().
  try:
    serve.SYSTEM.format(workdir="/app", mcp=serve.MCP_DIRECT, minutes=60)
    serve.SYSTEM.format(workdir="/app", mcp=serve.MCP_CATALOG.format(catalog="x"), minutes=60)
    ok = True
    err = ""
  except Exception as exc:  # pylint: disable=broad-except
    ok, err = False, repr(exc)
  check("system: formats with the mcp section in place", ok, err)

  # The word "done" in the smoke task must not collide with a tool-name answer:
  # the prompt tells the model to check the file content, not to echo names.
  body = serve.SYSTEM.format(workdir="/app", mcp=serve.MCP_DIRECT, minutes=60)
  check("system: carry the tool rules into the rendered system prompt",
        "confirm it holds the returned value" in body)
  check("system: no double blank line from the concatenation",
        not re.search(r"\n\n\n", body))

  print()
  if FAILED:
    print(f"FAILED {len(FAILED)}: {', '.join(FAILED)}")
    return 1
  print("ALL PASSED")
  return 0


if __name__ == "__main__":
  sys.exit(main())