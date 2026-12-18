# Independent code review — `serve.py` (v3.3, master `0555740`)

Reviewer: session `38460983693620994` (T2, branch `agent/review`) · repo `ijok86037-cyber/ple-harness`.
Scope: `serve.py` (2533 lines, v3.3 = v3.2.2 + `635316c`), `tests/test_harness_v3.py`, with `taskbridge.py` read for semantics only (not reviewed).
No edits were made to `serve.py`; every patch below is a snippet for the owner to apply.

**How the review was done**

- Read all of `serve.py` and the test file; traced every call path of the v3 additions (deliverable gate, nudge, output contract, verifier, collapse guard, bit ledger) and the state they share with the base loop.
- Ran the existing suite on current master: all 7 tests pass (Python 3.12, `openai==3.26.1`, `websockets==15.0.1`).
- Ran targeted reproductions for each suspicion (scripted `FakeSession`/`Agent.verify()` calls and direct function calls). Each finding marked **[repro]** has one in the appendix.
- Ran `parse_deliverables` / `parse_output_contract` against the four dev-set instructions recoverable from the local run logs (`runs/*/.../trajectory.json`): fire-test-validation-memo, footing-settlement-verification, les-mesh-resolution, wind-diaphragm-shear.

---

## Ranked findings

| # | Sev | Finding | Lines |
|---|---|---|---|
| F1 | **High** | Verifier tool-call dispatch is unguarded: a tool call with a wrong/extra argument name (`bash(cmd=…)`, `read_file(file=…)`, missing `command`) raises `TypeError` (or `TaskError`) **out of `verify()` and out of `run()`**, ending the task early via the harness-error path in `taskbridge._session` | 1610–1631 |
| F2 | **High** | `parse_verdict_obj` lets a **nested** object's `"verdict"` override the outer verdict: `{"verdict": "FAIL", …, "notes": {"verdict": "PASS"}}` parses as **PASS** | 478–491 |
| F3 | Medium | Unparsable verdict → silent **PASS** with no re-ask (truncated JSON, Python single quotes, trailing comma) | 1570–1577 |
| F4 | Medium | `parse_deliverables` **misses the footing task entirely** (returns `[]` → gate, nudge and the verifier's deliverable state are inert for it), and accepts non-paths like `max_output_tokens` | 408–445 |
| F5 | Medium-low | `parse_output_contract` misses the common `./output/` form; scope is cut at 900 chars after the heading | 448–475 |
| F6 | Low | `recomputed_ok` accepts any non-empty string (`["x"]` → True) — the recompute gate is trivially satisfiable | 494–509 |
| F7 | Low | Gate / verifier eligibility tests use a stale `left` (taken before `complete()`), so a long model call can start a verifier round with < `VERIFY_MIN_SECONDS` actually left | 1219, 1256–1258, 1300–1302 |
| F8 | Low | `verify()` restores messages/tools/prompt_tokens but not request-shaping state changed by `remedy()` inside the verifier (`effort`, `responses`, `token_limit`, `output_ceiling`, `context_window`) nor the ledger (`bits`, `compactions` via `compact()`) | 1503, 1636–1637 |
| F9 | Low (compat) | `VERIFY_WRAP_NOW` is appended as a `user` message right after `tool` message(s) | 1538–1543 |
| F10 | Low | Collapse guard: near-duplicate terms, system-prompt example paths harvested, tokens like `file=/x/y.csv` missed (`=` not a split char), only first 20 000 chars of each message scanned | 539–610 |
| F11 | Info | v3.3 directory gate: any one non-empty file inside `output/` satisfies the gate even when the named deliverable is absent or corrupt | 1419–1426 |
| F12 | Trivial | README says `VERIFY_MAX_STEPS` default 20, code default 24; `self._deliverable_present` is dead | README:20 vs 91; 1167 |

**The five suspects named in T2, verdict first** (details in the sections below):

| T2 suspect | Verdict |
|---|---|
| `VERIFY_WRAP_NOW` injected right after a tool message | Not a protocol bug for the OpenAI Chat Completions format the harness speaks (assistant(tool_calls) → tool → user is legal). Compatibility nit only → **F9** |
| `parse_verdict_obj` edge cases | **Real**: nested-object override (**F2**) and fail-open on unparsable verdict (**F3**); two more behaviors noted under F2 (single-quoted dict → None → PASS; `"PASS (caveat)"` → FAIL) |
| `verify()` restore when an exception escapes | **False positive** as stated — `finally` does restore all three saved values, verified by repro (appendix A3). What *is* real: the exception escapes `verify()` at all (**F1**) and some state is not restored (**F8**) |
| collapse-guard regexes | No correctness bug; noise only (**F10**) |
| `parse_deliverables` false positives | Confirmed (`max_output_tokens`) **plus a bigger false negative**: the footing instruction parses to `[]` (**F4**) |

---

## F1 — High — verifier tool dispatch can crash the run (`TypeError` / `TaskError` escapes)

**Where:** `serve.py:1610-1631` (`verify()`), compare with `run_tool()` at `2224-2267`.

```python
        for call, a in zip(calls, args):
          name = call["name"]
          if isinstance(a, dict) and name == "bash":
            ...
            out = clip(await self.bash(**a))      # line 1615
            inspected += 1
          elif isinstance(a, dict) and name == "read_file":
            out = clip(await self.read_file(**a))  # line 1618
```

`verify()` calls `self.bash(**a)` / `self.read_file(**a)` **without any `try`**. The worker path (`run_tool`) wraps its dispatch in `except taskbridge.TaskError` + `except (AttributeError, KeyError, TypeError, ValueError, RuntimeError)` (`2260-2267`); the verifier path does not. So:

- `{"name": "bash", "arguments": {"cmd": "cat output/r.md"}}` (wrong key — models do this), `{"command": "ls", "timeout": 30}` (extra key), `{"name": "read_file", "arguments": {}}` (missing `path`) → `TypeError: Agent.bash() got an unexpected keyword argument 'cmd'`;
- a `taskbridge.TaskError` from `session.exec` (evaluator-side error, e.g. command rejected) → also escapes.

**Evidence [repro A1/A2]:** `asyncio.run(agent.verify())` raised `TypeError: Agent.bash() got an unexpected keyword argument 'cmd'`; with `taskbridge.TaskError` the same path applies.

**Why it matters:** the exception propagates `verify()` → `run()` → `solve()` → `taskbridge._session`, which (`taskbridge.py:600-620`) logs `harness error: TypeError…` and:
- if `session.final_message` is set (it usually is: the worker's last text was stored at `serve.py:1241`) → sends `done` with that **pre-verification** final message and the task ends there: zero further verifier rounds, zero feedback to the worker, gate/verify state lost;
- if not → sends `{"type": "error"}` for the whole task.

Cost is one botched verifier reply away from a lost verification round (in the worst case a lost task). Observed verifier vocab in the recorded runs was clean, so this has not bitten yet — it is a latent crash, not a regression.

**Minimal patch** (`serve.py:1610-1631`):

```python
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
              taskbridge.TaskError, AttributeError, KeyError, TypeError,
              ValueError, RuntimeError,
          ) as exc:
            out = f"error: {type(exc).__name__}: {exc}"
          if inspected_call:
            inspected += 1
```

(Do **not** simply delegate to `self.run_tool`: `run_tool` also accepts MCP tool names, which the read-only verifier must not reach.)

**Test to add:** scripted `verify()` whose first reply calls `bash(cmd=…)`; assert it returns `(True, …, …)` (PASS fallback) and logs no exception, and that the next reply can still give a verdict.

---

## F2 — High — a nested `"verdict"` key overrides the outer verdict (FAIL → PASS)

**Where:** `serve.py:478-491` (`parse_verdict_obj`), used by `parse_verdict` (`512-536`) and by the recompute check (`1571-1573`).

```python
  for i, ch in enumerate(text or ""):
    if ch != "{":
      continue
    try:
      obj, _ = decoder.raw_decode(text[i:])
    except ValueError:
      continue
    if isinstance(obj, dict) and "verdict" in obj:
      found = obj
  return found
```

The scan tries **every `{`**, including `{` characters *inside* an object that was already decoded. The last decodable object with a `verdict` key wins, and a nested object appears later in the text than its parent.

**Evidence [repro B]:**

| input | `parse_verdict_obj` | `parse_verdict` |
|---|---|---|
| `{"verdict": "FAIL", "issues": ["x"], "notes": {"verdict": "PASS"}}` | `{"verdict": "PASS"}` | **`(True, [])`** |
| `{"verdict": "PASS", "recomputed": ["a"], "rounds": [{"verdict": "FAIL"}]}` | `{"verdict": "FAIL"}` | `(False, [])` |

Both directions are wrong; the first is fail-open (a FAIL verdict that also carries a per-item/per-round verdict object — a plausible verbose-verifier shape — is accepted as PASS and the worker is never given the defect list). Note the escaped-quote case is safe: `{"verdict":"FAIL","issues":["claims {\"verdict\":\"PASS\"} …"]}` parses as FAIL (repro B).

**Minimal patch** — skip past a decoded object instead of re-scanning inside it:

```python
def parse_verdict_obj(text: str) -> dict[str, Any] | None:
  """Returns the last decodable JSON object that has a `verdict` key."""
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
    if isinstance(obj, dict) and "verdict" in obj:
      found = obj
    i = end  # nested objects are part of this one, not a separate verdict
  return found
```

Trade-off (documented): `{"result": {"verdict": "PASS"}}` — a wrapper object with no verdict of its own — is no longer picked up. If that shape must also work, recurse into a decoded dict only when it has no `"verdict"` key of its own (never let an inner verdict override an outer one).

Two related, lower-impact behaviors worth knowing (no patch needed):
- Python-style `{'verdict': 'FAIL', 'issues': ['x']}` and JSON with a trailing comma decode to `None` → **PASS** fallback (this is F3).
- `{"verdict": "PASS (caveat)", …}` → `verdict == "PASS"` is False → treated as FAIL with an empty issue list → generic feedback. Conservative, acceptable.

**Tests to add:**

```python
def test_verdict_nested_not_override():
  assert serve.parse_verdict(
      '{"verdict": "FAIL", "issues": ["x"], "notes": {"verdict": "PASS"}}'
  ) == (False, ["x"])
```

---

## F3 — Medium — unparsable verdict silently becomes PASS, with no re-ask

**Where:** `serve.py:1570-1577`.

```python
        if not calls:
          vobj = parse_verdict_obj(reply.text)
          verdict = parse_verdict(reply.text)
          if verdict is None:
            await self.session.log(
                "verifier: no JSON verdict found; verdict = PASS"
            )
            break
```

The harness re-asks twice for a *weak* PASS (`VERIFY_INSPECT_FIRST` 1579-1588, `VERIFY_NO_RECOMPUTE` 1589-1603) but a reply whose verdict cannot be decoded at all — e.g. cut off at the output limit (`finish == "length"`), single quotes, trailing comma, or the JSON written to a file instead of printed — falls straight through to PASS. Same root cause as the v3.2 `step budget used; verdict = PASS` fallback seen in `foot1`/`fire1`.

**Evidence [repro B/C]:** `'{"verdict": "FAIL", "issues": ["x"]'` (missing brace, what a truncated reply looks like) → `verify()` returned `(True, [])`, log line `verifier: no JSON verdict found; verdict = PASS`.

**Minimal patch:** add a module constant and one flag next to `forced_recompute` (`1535`):

```python
VERIFY_FORMAT_NOW = """Your reply did not contain a parsable verdict. Reply now with a single JSON \
line and nothing else — double-quoted JSON only: {"verdict": "PASS", "checked": [...], "recomputed": [...]} \
or {"verdict": "FAIL", "issues": [...]}."""
```

```python
    forced_recompute, py_ran, forced_wrap = False, False, False
    forced_format = False
    ...
          if verdict is None:
            if not forced_format:
              forced_format = True
              await self.session.log(
                  "verifier: no parsable verdict; re-asked for the JSON line"
              )
              self.messages.append({"role": "user", "content": VERIFY_FORMAT_NOW})
              continue
            await self.session.log(
                "verifier: no JSON verdict found; verdict = PASS"
            )
            break
```

Bounded (one retry), same PASS fallback afterwards, no behavior change for replies that already parse.

---

## F4 — Medium — `parse_deliverables`: a real dev task parses to `[]`, and identifiers become candidates

**Where:** `serve.py:408-445`.

**False negative (important).** The footing instruction ends: *"Save it as Thelbridge_Verification_Memo_Item051_BlockC.docx."* — plain prose, not backticked, no leading `/`. Both extractors miss it:

- the backtick loop (`422-432`) has nothing to look at;
- the prose regex (`435-440`) is `(?:saved|save|…)\s+(?:as|to|at|in)\s+`?`(/[\w./-]{3,200})`?` — it requires the verb to be **immediately** followed by the preposition (so "Save **it** as …" fails) and an **absolute** `/` path (so a bare file name fails).

**Evidence [repro D]:**

| instruction (from the dev-set trajectories) | `parse_deliverables` |
|---|---|
| footing: "Save it as Thelbridge_Verification_Memo_Item051_BlockC.docx." | `[]` |
| fire: "…under `` `output/` ``…" | `['output/']` (+ `parse_output_contract` adds `/app/files/output`) |
| les: "…saved as /filesystem/CFDME-2025-041_resolution_note_revA.docx please." | `['/filesystem/CFDME-…_revA.docx']` |
| wind: absolute path in prose + `` `output/submission.zip` `` | 3 candidates (absolute, relative, `/app/files/output/submission.zip`) |

Consequence for footing (1 of 29 dev tasks): `self.deliverables == []` → `check_deliverables` returns `(True, "")` immediately (`1375-1376`) → gate condition `… and self.deliverables` (`1259`) is False → **the deliverable gate never runs**; `nudge_deliverable` returns at `1449` → **no nudges**; `verify()` state is "no deliverable path was parsed from the instruction." (`1500-1501`). Corroborated by the logs: `foot1` and `foot2` harness logs contain zero `deliverable gate` / `deliverable nudge` lines.

**False positives.** Line `427` accepts any backticked token containing the substring `output`/`deliverable`/`submission` with no space: `` `max_output_tokens` `` (no dot, no slash) becomes a candidate deliverable; `check_deliverables` then reports it as missing in the gate message and `nudge_deliverable` runs `test -e max_output_tokens` (`1456-1459`). [repro D] `parse_deliverables("Set `max_output_tokens` to 8000 …")` → `['max_output_tokens', …]`. Harmless when another candidate exists (the gate passes if **any** candidate is usable, `1415-1439`), but if the true deliverable was prose-only (footing) the candidate list is pure noise.

**Minimal patch:**

```python
# line 427: keep only path-shaped tokens (a slash or a file extension)
    if not ("output" in low or "deliverable" in low or "submission" in low):
      continue
    if "/" not in t and not re.search(r"\.[A-Za-z0-9]{1,8}$", t):
      continue  # e.g. `max_output_tokens`, `output_format`

# lines 435-440: allow up to 3 words between the verb and the preposition,
# and an absolute path or a bare file name with a known extension
  for m in re.finditer(
      r"(?:saved|save|written|write|stored|store|delivered|deliver|placed|place)"
      r"(?:\s+[\w'\-]+){0,3}\s+(?:as|to|at|in)\s+`?"
      r"(/[\w./-]{3,200}|[\w./-]*[\w-]\.(?:docx|xlsx|pptx|pdf|zip|csv|tsv|md"
      r"|txt|json|py|dxf|ifc|dwg|png|jpg|svg|html))`?",
      instruction or "",
      re.I,
  ):
```

Checks after patch (append `A` to the table above): footing → `['Thelbridge_Verification_Memo_Item051_BlockC.docx']`; fire/les/wind unchanged; `max_output_tokens` → dropped.

Note the bare filename stays relative, so `check_deliverables` resolves it against the exec cwd (= `session.workdir`, `taskbridge.py:221-241`), which is what the instruction means.

---

## F5 — Medium-low — `parse_output_contract` misses `./output/`

**Where:** `serve.py:448-475`.

```python
  m = re.search(r"where to put your answer(.{0,900})", text, re.I | re.S)   # 461
  scope = m.group(1) if m else text
  for tok in re.findall(r"`([^`\n]{1,80})`", scope):                        # 463
    t = tok.strip().rstrip("/")
    ...
    if not (low == "output" or low.startswith("output/")): continue
```

- `` `./output/` `` → `t = "./output"` → neither `== "output"` nor `startswith("output/")` → skipped, and the `under output` fallback (`473-474`) does not match either. [repro C] `parse_output_contract("## Where to put your answer\n\nSave everything under \`./output/\` …", "/app/files")` → `[]`.
- The heading window is 900 chars; a "Where to put your answer" section that lists several files or prose before the backticked path can lose tokens beyond 900 chars.

**Minimal patch:**

```python
  for tok in re.findall(r"`([^`\n]{1,80})`", scope):
    t = tok.strip().rstrip("/")
    if t.startswith("./"):
      t = t[2:]
    ...
```

and widen `.{0,900}` to `.{0,1600}` (or `(.+?)(?:\n#+\s|\Z)`).

---

## F6 — Low — `recomputed_ok` accepts any non-empty string

**Where:** `serve.py:494-509`.

```python
    elif str(item).strip():
      return True
```

`["x"]` counts as a recomputation — the existing test at `tests/test_harness_v3.py:99` even asserts it. A lazy verifier can write `"recomputed": ["n/a"]` and satisfy the v3.2 recompute gate. The prompt asks for one entry per number with claim / value_in_deliverable / recomputed_value / source / how; the gate should require at least a minimal shape.

**Minimal patch:**

```python
    if isinstance(item, dict):
      filled = [str(v).strip() for v in item.values() if str(v).strip()]
      if len(filled) >= 2 and sum(len(v) for v in filled) >= 20:
        return True
    elif len(str(item).strip()) >= 20:
      return True
```

(update `tests/test_harness_v3.py:99` accordingly: `["x"]` and `[{}]` → False; `["no quantitative claims in the deliverable: …"]` → True).

---

## F7 — Low — gate / verifier eligibility use a stale `left`

**Where:** `serve.py:1219` (`left = self.session.time_left()` at loop top), then used after `await self.complete(...)` at `1256-1258` (`left > self.finish_margin`) and `1300-1302` (`left > VERIFY_MIN_SECONDS`). A single completion can run for many minutes (the client timeout is 900 s, `173`), so `left` can be off by that much: a verifier round may be started when fewer than `VERIFY_MIN_SECONDS` actually remain (verify() then usually exits on its first `left < stop_below` check and logs `verdict = PASS`), or the gate may "reject" when there is no time to answer.

**Minimal patch:** right after the `try/except` around `complete()` (`1222-1230`), before line 1231:

```python
      left = self.session.time_left()
```

(`verify()` itself re-reads `time_left()` every step at `1544`; only the entry conditions in `run()` are stale.)

---

## F8 — Low — `verify()` restores the conversation but not all state it can change

**Where:** `serve.py:1503` (`saved = (self.messages, self.tools, self.prompt_tokens)`), `1636-1637` (restore).

**Restore on exception escape works** — see "false positives" below. What is *not* restored: a call inside the verifier that trips `remedy()` (`1839-1873`) or `compact()` (`2385-2484`) mutates `self.output_ceiling`, `self.token_limit`, `self.effort`, `self.responses`, `self.context_window` and, through `compact()` (`2480-2481`), `self.compactions` and `self.bits |= BIT_COMPACTED` — the ledger then reports `compacted` in the worker's next `[state]` line although the worker context was never compacted.

Most of these (`context_window`, `responses`, `effort`) are facts about the endpoint and arguably fine to keep. **Minimal patch** — at least keep the ledger honest:

```python
    saved = (self.messages, self.tools, self.prompt_tokens)
    saved_bits, saved_compactions = self.bits, self.compactions
    ...
    finally:
      self.messages, self.tools, self.prompt_tokens = saved
      self.bits, self.compactions = saved_bits, saved_compactions
```

---

## F9 — Low / compatibility — `VERIFY_WRAP_NOW` appended after a `tool` message

**Where:** `serve.py:1538-1543`.

```python
        if step_i == VERIFY_MAX_STEPS - 4 and not forced_wrap:
          forced_wrap = True
          self.messages.append({
              "role": "user",
              "content": VERIFY_WRAP_NOW,
          })
```

This fires at the top of the loop, i.e. exactly when the previous iteration appended tool results — the last message is `role: "tool"`. For the OpenAI Chat Completions format the harness speaks this is valid (`assistant(tool_calls)` → `tool` → `user`); it is not a bug. Two caveats: (a) if the previous step was a re-ask (`VERIFY_INSPECT_FIRST` / `VERIFY_NO_RECOMPUTE`), this yields two consecutive `user` messages; (b) a provider that enforces strict user/assistant alternation could reject the sequence. No such failure in the recorded runs.

**Optional hardening:**

```python
        if step_i == VERIFY_MAX_STEPS - 4 and not forced_wrap:
          forced_wrap = True
          if self.messages and self.messages[-1].get("role") == "tool":
            self.messages[-1]["content"] += "\n\n" + VERIFY_WRAP_NOW
          else:
            self.messages.append({"role": "user", "content": VERIFY_WRAP_NOW})
```

Also note the step budget counts **iterations**, not tool calls, while the prompt tells the verifier "at most {steps} tool calls" (`235`): a reply with N parallel calls consumes one `step_i`. Harmless (inspected is counted separately), just an imprecise promise.

---

## F10 — Low — collapse guard: noise, not a correctness bug

**Where:** `serve.py:539-610` (`FACT_PATH_RE`, `FACT_SPLIT_RE`, `extract_fact_terms`, `collapse_guard`); call site `2461-2478`.

- `FACT_SPLIT_RE` (`544`) has no `=`: `file=/work/out/x.csv` is one token and fails `FACT_PATH_RE` → missed.
- Only `content[:20000]` of each message is scanned (`576`, `580`) — a 30 000-char clipped tool result loses its last third.
- Assistant tool-call **arguments** are not scanned: an assistant message with `content=None` becomes the string `"null"` (`573-575`). Paths written via `write_file` still arrive through the tool result text (`"… now holds N bytes"`), so this is a recall gap, not a loss.
- `extract_fact_terms` starts from `messages[:cut]`, which includes the **system prompt and the task instruction** (`2461`), so example paths from the prompt are harvested; and the same deliverable appears in up to four spellings (absolute, `/app/files/...`, relative, basename) because dedupe is exact-string only (`565`). [repro E] with the wind instruction the guard listed 7 items for a trivial notes string: `/filesystem/…/output/submission.zip`, `submission.zip`, `output/submission.zip`, `/app/files/output/submission.zip`, `output/report.docx`, `build/make.py`, `v1.2/x.csv` — 4 are the same file and `output/report.docx` is the system prompt's example. `https://…` and `2024/01/02` are correctly rejected.
- A `=`, or suffix dedupe in `missing`, would cut most of the noise:

```python
FACT_SPLIT_RE = re.compile(r"[\s`'\"(),;:\[\]{}<>|=]+")
```
```python
  missing = [t for t in extract_fact_terms(removed, deliverables)
             if t.lower() not in low]
  missing = [t for t in missing
             if not any(o != t and o.endswith(t) for o in missing)]
```

No regex matches a non-path as a path in the cases tested (`v1.2/x.csv` is a version-like token ending in a known extension — acceptable).

---

## F11 — Info — v3.3 directory deliverable passes the gate on any non-empty file

**Where:** `serve.py:1386-1393, 1419-1426` (added by `635316c`).

For a directory deliverable (`/app/files/output`, from the output contract), `good = True` as soon as **one** non-empty file exists anywhere under it (`nf > 0`). The gate no longer checks the specific file names the instruction backticked inside `output/` (those are separate candidates, but `good` is OR-ed, `1415-1439`). A scratch/notes file in `output/` therefore satisfies the gate while the required `submission.zip` is missing or broken. This is the deliberate trade-off that unblocks the fire-test task (whose contract is a directory); flagging it only so it is a known, chosen behaviour. If wanted later: treat a candidate that *is* in `self.output_contract` as satisfied only when every other candidate under it also exists.

Also minor: `check_deliverables` returns `(True, "")` on any exception/parse hiccup (`1407-1412`) — a stderr line after the python JSON (`lines[-1]`, `1409-1410`) silently disables the gate for that call; and `nudge_deliverable` builds its shell test with `json.dumps(p)` (`1456-1459`) rather than `shlex.quote` — fine for normal paths, fragile for `$`/backticks in a filename.

---

## F12 — Trivial

- `README.md:20` documents `VERIFY_MAX_STEPS (20)`; the code default is 24 (`serve.py:91`). Pick one.
- `self._deliverable_present` (`serve.py:1167`) is assigned and never read.
- `run()`'s `text = visible(head + reply.text)` / `session.final_message = text` at `1239-1241` also fires for interim replies that contain text *and* tool calls; intended fallback for time-outs, just noting it is overwritten on every such turn.

---

## Suspects that are NOT bugs (false positives), with evidence

1. **`verify()` restore when an exception escapes** — `finally: self.messages, self.tools, self.prompt_tokens = saved` (`1636-1637`) runs on every exit. [repro A3] with worker messages seeded and `complete` returning `read_file(file=…)` (a `TypeError`), the exception escaped but `agent.messages`, `len(agent.tools)` and `agent.prompt_tokens` were all restored to their pre-verify values. The real issues in this area are F1 (the exception escapes at all) and F8 (state outside the tuple).
2. **`VERIFY_WRAP_NOW` after a tool message** — legal message order in the OpenAI format; see F9 for the optional hardening.
3. **Escaped quotes inside the verdict JSON** — `{"verdict":"FAIL","issues":["… {\"verdict\":\"PASS\"} …"]}` parses as FAIL correctly [repro B]; the override in F2 needs an unescaped nested object.
4. **`parse_arguments` with malformed tool arguments** — non-dict / `NaN` / junk is rewritten to `"{}"` and returned as an error string; the loop appends it as the tool result and does not crash (`613-644`, `1342-1346`).
5. **Worker-path tool dispatch** — `run_tool` converts `TaskError`, `TypeError`, `KeyError`, `ValueError`, `RuntimeError`, `AttributeError` into `error: …` strings (`2258-2267`).
6. **`compact()` turn alignment** — after `cut = len(messages) - 6`, the `while cut > 3 and messages[cut]["role"] == "tool": cut -= 1` loop (`2432-2433`) plus the `cut < 10` bail-out (`2434-2435`) guarantee the kept slice never starts with an orphan `tool` message, and the new notes message is inserted between `messages[:2]` and an assistant-or-user message (`2467-2479`).
7. **`complete()` retry loop** — bounded by `RETRY_WAITS` (`113`), checks the deadline before sleeping (`1827-1833`), and every `remedy()` branch changes state so a 400 cannot loop forever (`1839-1873`).
8. **`marked()`** copies the message list before adding `cache_control` (`807`), so the stored conversation is untouched.
9. **`reply.finish == "length"` with tool calls** — truncated arguments are rejected by `parse_arguments` into an error string, which the verifier loop accepts as `out = a` (`1620-1621`) and the worker loop appends as a tool result (`1342-1346`).

---

## Appendix — reproductions (run from the repo root with `openai` installed)

All repros import the module the same way the test file does (`MODEL_NAME/BASE_URL/API_KEY` dummies, `FakeSession` from `tests/test_harness_v3.py`).

- **A1/A2 (F1)** — `Agent.verify()` with `complete` scripted to return `("bash", {"cmd": "cat output/r.md"})` → `TypeError: Agent.bash() got an unexpected keyword argument 'cmd'` escapes `asyncio.run(agent.verify())`. Same with `read_file({"file": …})`.
- **A3 (false positive)** — seed `agent.messages=[system,user,assistant]`, `agent.prompt_tokens=123`; trigger the same `TypeError`; after it, `agent.messages == before`, `len(agent.tools) == 4`, `agent.prompt_tokens == 123`.
- **B (F2/F3)** — `parse_verdict('{"verdict": "FAIL", "issues": ["x"], "notes": {"verdict": "PASS"}}')` → `(True, [])`; `verify()` with a reply `'{"verdict": "FAIL", "issues": ["x"]'` (no closing brace) → `(True, [])`, log `verifier: no JSON verdict found; verdict = PASS`.
- **C (F5)** — `parse_output_contract("## Where to put your answer\n\nSave everything under `./output/` in this workspace.", "/app/files")` → `[]`.
- **D (F4)** — `parse_deliverables("Save it as Thelbridge_Verification_Memo_Item051_BlockC.docx.")` → `[]`; `parse_deliverables("Set `max_output_tokens` to 8000 and answer in `output_format.json`. …")` → `['max_output_tokens', 'output_format.json', …]`.
- **E (F10)** — `collapse_guard([system, user(wind instruction), 2 tool results], "a very short summary with nothing in it", deliverables)` → 7 items (listed in F10).

Suggested new tests for `tests/test_harness_v3.py`:

```python
def test_verdict_edges():
  assert serve.parse_verdict(
      '{"verdict": "FAIL", "issues": ["x"], "notes": {"verdict": "PASS"}}'
  ) == (False, ["x"])
  assert serve.parse_verdict("{'verdict': 'FAIL', 'issues': ['x']}") is None

def test_output_contract_dot_slash():
  assert serve.parse_output_contract(
      "Where to put your answer\n\nSave under `./output/`.", "/w"
  ) == ["/w/output"]

def test_deliverable_prose():
  assert serve.parse_deliverables(
      "Save it as Memo_Item051.docx."
  ) == ["Memo_Item051.docx"]
  assert serve.parse_deliverables("Set `max_output_tokens` to 8000.") == []
```