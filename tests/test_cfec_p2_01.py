"""P2-01 CFEC tests: DeliverableSpec compile, skeleton preflight, revalidation
validator, env wiring, and structure scan.  Runs without pytest."""
import asyncio
import importlib.util
import inspect
import json
import os
import subprocess
import sys
import tempfile
import types
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("MODEL_NAME", "dummy")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

import cfec
import serve

INSTR = '''## Deliverables

Package the following into `output/submission.zip`:

- `calc_book.xlsx`: a workbook with exactly two sheets. Sheet `Inputs`, columns `item, value, unit, source`. Sheet `Results`, columns `case_id, demand, margin`. One row per case.
- `report.docx`: a memo with a section titled "Method" and a section titled "Results".
- `data.json`: JSON with field `summary` and field `method`.

Run headless in 300 s. Every numeric value must include its unit.
Report lengths in `mm` and round to 2 decimal places.
'''
PATHS = ["output/submission.zip", "output/calc_book.xlsx",
         "output/report.docx", "output/data.json"]


def _compile(wd=None):
    base = serve.parse_contract_spec(INSTR)
    return cfec.compile_deliverable_spec(
        INSTR, base_contract=base, deliverable_paths=PATHS,
        workdir=wd or tempfile.mkdtemp()), base


def _probe(wd, deliverables=None):
    out_dir = tempfile.mkdtemp()
    out = os.path.join(out_dir, "probe.json")
    cfg = {"out": out, "deliverables": (deliverables or PATHS)[:8]}
    env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
    r = subprocess.run([sys.executable, "-c", serve.HC_PROBE_PY],
                       cwd=wd, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-500:]
    with open(out, encoding="utf-8") as fh:
        return json.load(fh)


def _valid_files(wd):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Inputs"
    ws.append(["item", "value", "unit", "source"])
    ws.append(["sand", 1.5, "kg", "instr"])
    ws2 = wb.create_sheet("Results")
    ws2.append(["case_id", "demand", "margin"])
    ws2.append(["C1", 10.0, 2.5])
    xlsx_path = os.path.join(wd, "output", "calc_book.xlsx")
    os.makedirs(os.path.dirname(xlsx_path), exist_ok=True)
    wb.save(xlsx_path)

    docx_path = os.path.join(wd, "output", "report.docx")
    with open(docx_path, "wb") as fh:
        fh.write(cfec._minimal_docx_bytes("report", ["Method", "Results"]))
    with open(os.path.join(wd, "output", "data.json"), "w", encoding="utf-8") as fh:
        json.dump({"summary": "ok", "method": "deterministic"}, fh)
    zip_path = os.path.join(wd, "output", "submission.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for nm in ("calc_book.xlsx", "report.docx", "data.json"):
            z.write(os.path.join(wd, "output", nm), nm)


def test_env_switch_parsing():
    # default OFF at import time (unless CI explicitly enables it)
    assert os.environ.get("CFEC_ENABLED", "0") in ("0", "", "false", "off")
    for val, want in (("0", False), ("1", True), ("true", True), ("off", False)):
        env = dict(os.environ, CFEC_ENABLED=val, CFEC_SKELETON_ENABLED="1",
                   CFEC_FINAL_REVALIDATION="1", CFEC_FINAL_MAX_BOUNCES="2")
        r = subprocess.run(
            [sys.executable, "-c",
             "import serve; print(int(serve.CFEC_ENABLED), int(serve.CFEC_SKELETON_ENABLED), int(serve.CFEC_FINAL_REVALIDATION), serve.CFEC_FINAL_MAX_BOUNCES)"],
            cwd=ROOT, env=env, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-300:]
        got = [int(x) for x in r.stdout.split()[:3]] + [int(r.stdout.split()[3])]
        assert got[0] == int(want), (val, got)
        assert got[1:] == [1, 1, 2], got
    assert serve.BIT_CFEC == 256
    assert "cfec" in serve.Agent.state_line.__code__.co_consts or any(
        isinstance(c, tuple) and "cfec" in c for c in serve.Agent.state_line.__code__.co_consts)


def test_compile_contract_and_obligations():
    spec, base = _compile()
    assert spec["schema_version"] == "cfec-deliverable-spec/1"
    assert spec["status"] == "compiled", spec.get("errors")
    assert spec["archive"] == "submission.zip"
    by = {d["name"]: d for d in spec["deliverables"]}
    assert set(by) == {"calc_book.xlsx", "report.docx", "data.json"}
    x = by["calc_book.xlsx"]
    assert [s["name"] for s in x["sheets"]] == ["Inputs", "Results"]
    assert x["sheets"][0]["columns"] == ["item", "value", "unit", "source"]
    assert x["sheets"][1]["columns"] == ["case_id", "demand", "margin"]
    assert x["required_fields"] == []  # fields of data.json must not leak here
    assert by["data.json"]["required_fields"] == ["summary", "method"]
    assert by["report.docx"]["required_sections"] == ["Method", "Results"]
    assert "mm" in by["calc_book.xlsx"]["units"]
    assert "2" in by["calc_book.xlsx"]["precision"]
    assert any(o["kind"] == "unit_precision" for o in spec["obligations"])
    for d in spec["deliverables"]:
        assert d["path"] == "output/" + d["name"]
        assert d["container"] == "submission.zip"
    kinds = {o["kind"] for o in spec["obligations"]}
    for need in ("file_exists", "archive_valid", "archive_contains", "format_valid",
                 "required_sheet", "required_columns", "required_section",
                 "required_field", "explicit_requirement"):
        assert need in kinds, need
    for ob in spec["obligations"]:
        assert ob.get("source_quote"), ob
        assert ob.get("source_locator"), ob
    assert spec["stats"]["checkable_obligations"] > 0
    assert spec["stats"]["deferred_obligations"] > 0
    assert spec["notes"]["model_used_for_compile"] is False
    # every deliverable has at least one file_exists; archive contract has member check
    ac = [o for o in spec["obligations"] if o["kind"] == "archive_contains"]
    assert ac and set(ac[0]["params"]["members"]) == {"calc_book.xlsx", "report.docx", "data.json"}


def test_compile_no_contract_and_compile_failed():
    # A pure direct-answer instruction is an explicit no_contract skip.
    direct = cfec.compile_deliverable_spec("Just answer in one sentence.",
                                           base_contract={"files": []})
    assert direct["status"] == "no_contract"
    assert direct["errors"] == []
    assert direct["notes"]["no_contract_is_explicit_skip"] is True
    p_direct = cfec.worker_prompt(direct)
    assert "no_contract" in p_direct and "skipped" in p_direct
    # An instruction that asks for a file but yields no parsed deliverable is
    # an explicit compile failure (fail closed), never no_contract.
    hinted = cfec.compile_deliverable_spec(
        "Create `output/report.docx` with a Methods section. Save the file to output/.",
        base_contract={"files": []})
    assert hinted["status"] == "failed"
    assert any(e["code"] == "E_EMPTY_CONTRACT" for e in hinted["errors"])
    assert hinted["stats"]["deliverables"] == 0
    assert hinted["stats"]["checkable_obligations"] == 0
    p_failed = cfec.worker_prompt(hinted)
    assert "failed" in p_failed and "compile failure" in p_failed
    # Bad file entries also fail closed.
    bad = cfec.compile_deliverable_spec(
        "Create `output/report.docx`.",
        base_contract={"files": [{"name": ""}]})
    assert bad["status"] == "failed"
    assert any(e["code"] == "E_BAD_FILE_ENTRY" for e in bad["errors"])


def test_skeleton_preflight_and_no_overwrite():
    wd = tempfile.mkdtemp()
    spec, base = _compile(wd)
    pre = cfec.write_minimal_skeletons(spec, wd)
    assert pre["ok"], pre["errors"]
    for nm in ("calc_book.xlsx", "report.docx", "data.json", "submission.zip"):
        p = os.path.join(wd, "output", nm)
        assert os.path.getsize(p) > 0, nm
    with zipfile.ZipFile(os.path.join(wd, "output", "submission.zip")) as z:
        assert {"calc_book.xlsx", "report.docx", "data.json"} <= set(z.namelist())
    snap = _probe(wd)
    recs = snap["files"]
    assert recs["submission.zip"].get("zip_ok") is True
    assert recs["report.docx"].get("docx_ok") is True
    assert recs["data.json"].get("json_ok") is True
    sheets = {s["name"]: s for s in recs["calc_book.xlsx"].get("sheets") or []}
    assert sheets["Inputs"]["headers"] == ["item", "value", "unit", "source"]
    assert sheets["Results"]["headers"] == ["case_id", "demand", "margin"]
    # skeleton alone already satisfies deterministic revalidation (legal minimum)
    res = cfec.revalidate_deliverable_spec(spec, snap, workdir=wd,
                                           validate_contract_fn=serve.validate_contract,
                                           base_contract=base)
    assert res["ok"], res["defects"]
    assert res["fresh_snapshot_used"] is True
    assert res["model_used_for_revalidation"] is False
    # existing non-empty file is never overwritten
    custom = os.path.join(wd, "output", "data.json")
    with open(custom, "w", encoding="utf-8") as fh:
        fh.write('{"summary": "KEEP", "method": "KEEP"}')
    pre2 = cfec.write_minimal_skeletons(spec, wd)
    assert "output/data.json" in pre2["skipped_existing"]
    with open(custom, encoding="utf-8") as fh:
        assert "KEEP" in fh.read()


def test_revalidation_accepts_valid_final_files():
    wd = tempfile.mkdtemp()
    spec, base = _compile(wd)
    _valid_files(wd)
    snap = _probe(wd)
    res = cfec.revalidate_deliverable_spec(spec, snap, workdir=wd,
                                           validate_contract_fn=serve.validate_contract,
                                           base_contract=base)
    assert res["ok"], res["defects"]
    assert res["failed_obligations"] == 0
    assert res["checked_obligations"] > 10
    assert res["deferred_obligations"] == sum(
        1 for o in spec["obligations"] if o["kind"] == "explicit_requirement" or not o.get("checkable"))
    assert "calc_book.xlsx" in res["artifact_hashes"] and len(res["artifact_hashes"]["calc_book.xlsx"]) == 64
    assert res["final_artifact_sha256"] == res["artifact_hashes"]["calc_book.xlsx"]


def test_revalidation_detects_defects():
    wd = tempfile.mkdtemp()
    spec, base = _compile(wd)
    _valid_files(wd)
    # 1) missing section in docx + broken json + bad workbook sheet/column
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Inputs"
    ws.append(["item", "value", "unit"])  # missing source, missing Results sheet
    ws.append(["sand", 1.5, "kg"])
    wb.save(os.path.join(wd, "output", "calc_book.xlsx"))
    with open(os.path.join(wd, "output", "report.docx"), "wb") as fh:
        fh.write(cfec._minimal_docx_bytes("report", ["Method"]))
    with open(os.path.join(wd, "output", "data.json"), "w", encoding="utf-8") as fh:
        fh.write("{broken json")
    # archive intentionally omits data.json (loose file still exists)
    with zipfile.ZipFile(os.path.join(wd, "output", "submission.zip"), "w") as z:
        for nm in ("calc_book.xlsx", "report.docx"):
            z.write(os.path.join(wd, "output", nm), nm)
    snap = _probe(wd)
    res = cfec.revalidate_deliverable_spec(spec, snap, workdir=wd,
                                           validate_contract_fn=serve.validate_contract,
                                           base_contract=base)
    assert not res["ok"]
    blob = "\n".join(res["defects"])
    assert "CFEC_MISSING_SECTION" in blob and "Results" in blob
    assert "CFEC_BAD_JSON" in blob or "CFEC_MISSING_FIELD" in blob
    assert "CFEC_MISSING_SHEET" in blob and "Results" in blob
    assert "CFEC_MISSING_COLUMN" in blob and "source" in blob
    assert "CFEC_ARCHIVE_MEMBER" in blob and "data.json" in blob
    assert res["failed_obligations"] > 0
    # prompt lists concrete defects
    prompt = cfec.revalidation_prompt(res)
    assert "[harness CFEC final revalidation]" in prompt
    assert "CFEC_MISSING_SECTION" in prompt
    # 2) corrupt archive + missing loose files
    for nm in ("calc_book.xlsx", "report.docx", "data.json", "submission.zip"):
        os.remove(os.path.join(wd, "output", nm))
    os.makedirs(os.path.join(wd, "output"), exist_ok=True)
    with open(os.path.join(wd, "output", "submission.zip"), "w") as fh:
        fh.write("not a zip")
    snap2 = _probe(wd)
    res2 = cfec.revalidate_deliverable_spec(spec, snap2, workdir=wd,
                                            validate_contract_fn=serve.validate_contract,
                                            base_contract=base)
    assert not res2["ok"]
    b2 = "\n".join(res2["defects"])
    assert "CFEC_BAD_ARCHIVE" in b2 or "CFEC_BAD_FORMAT" in b2
    assert "CFEC_MISSING_FILE" in b2


def test_gate_bounce_pass_budget_convergence():
    loop = asyncio.new_event_loop()
    try:
        def mk(cfec_bounces=0, max_bounces=2, conv=False, left=600):
            a = serve.Agent.__new__(serve.Agent)
            a.cfec_spec = {"status": "compiled"}
            a.cfec_revalidation = {}
            a.cfec_bounces = cfec_bounces
            a.cfec_pass = False
            a.cfec_last_round = -1
            a.tool_rounds = 3
            a.bits = 0
            a.convergence = conv
            a.finish_margin = 60
            a.messages = []
            a.session = types.SimpleNamespace(
                time_left=lambda: left,
                log=lambda *a, **k: asyncio.sleep(0))
            return a

        old_en = serve.CFEC_ENABLED
        old_max = serve.CFEC_FINAL_MAX_BOUNCES
        serve.CFEC_ENABLED = True
        serve.CFEC_FINAL_MAX_BOUNCES = 2
        try:
            # bounce path: one nudge appended, budget increments
            a = mk()
            async def fail_check():
                return False, ["CFEC_MISSING_SECTION: report.docx misses section `Method`"], {
                    "ok": False, "defects": ["CFEC_MISSING_SECTION: report.docx misses section `Method`"]}
            a.cfec_final_check = fail_check
            assert loop.run_until_complete(a.cfec_gate()) == "bounce"
            assert a.cfec_bounces == 1 and len(a.messages) == 1
            assert "harness CFEC final revalidation" in a.messages[0]["content"]
            assert not a.cfec_pass
            # pass path: no bounce, bit set, cached for same tool round
            a.cfec_final_check = lambda: asyncio.sleep(0, result=(True, [], {"ok": True, "defects": []}))
            assert loop.run_until_complete(a.cfec_gate()) == "pass"
            assert a.cfec_pass and (a.bits & serve.BIT_CFEC)
            # cached pass does not re-run check in same round
            async def boom():
                raise AssertionError("should be cached")
            a.cfec_final_check = boom
            assert loop.run_until_complete(a.cfec_gate()) == "pass"
            # budget exhausted -> pass-through with logged residual defects
            b = mk(cfec_bounces=2)
            b.cfec_final_check = fail_check
            assert loop.run_until_complete(b.cfec_gate()) == "pass"
            assert len(b.messages) == 0 and b.cfec_bounces == 2
            # convergence mode does not bounce
            c = mk(conv=True)
            c.cfec_final_check = fail_check
            assert loop.run_until_complete(c.cfec_gate()) == "pass"
            assert len(c.messages) == 0 and c.cfec_bounces == 0
            # little time left does not bounce
            d = mk(left=60)
            d.cfec_final_check = fail_check
            assert loop.run_until_complete(d.cfec_gate()) == "pass"
            assert len(d.messages) == 0 and d.cfec_bounces == 0
        finally:
            serve.CFEC_ENABLED = old_en
            serve.CFEC_FINAL_MAX_BOUNCES = old_max
    finally:
        loop.close()


def test_compile_failed_and_no_contract_gate_semantics():
    loop = asyncio.new_event_loop()
    try:
        def mk(spec):
            a = serve.Agent.__new__(serve.Agent)
            a.cfec_spec = spec
            a.cfec_revalidation = {}
            a.cfec_bounces = 0
            a.cfec_pass = False
            a.cfec_last_round = -1
            a.tool_rounds = 1
            a.bits = 0
            a.convergence = False
            a.finish_margin = 60
            a.messages = []
            logs = []
            writes = []
            async def log(*args, **kw):
                logs.append(" ".join(str(x) for x in args))
            a.session = types.SimpleNamespace(
                time_left=lambda: 600, log=log)
            async def write_state(name, content):
                writes.append((name, json.loads(content)))
            a.write_state = write_state
            a._logs = logs
            a._writes = writes
            return a

        old_en = serve.CFEC_ENABLED
        serve.CFEC_ENABLED = True
        try:
            # no_contract: explicit skip, state written, gate skip, no CFEC bit.
            nc = cfec.compile_deliverable_spec(
                "Just answer in one sentence.", base_contract={"files": []})
            assert nc["status"] == "no_contract"
            a = mk(nc)
            ok, defects, res = loop.run_until_complete(a.cfec_final_check())
            assert ok and defects == [] and res["status"] == "no_contract"
            assert res["skipped"] is True
            assert a._writes[-1][0] == "cfec_revalidation.json"
            assert a._writes[-1][1]["status"] == "no_contract"
            assert loop.run_until_complete(a.cfec_gate()) == "skip"
            assert not (a.bits & serve.BIT_CFEC)

            # compile failure: fail-closed defects, state written, bounce,
            # and after budget spent residual pass without CFEC bit.
            failed = cfec.compile_deliverable_spec(
                "Create `output/report.docx` with a Methods section.",
                base_contract={"files": []})
            assert failed["status"] == "failed"
            b = mk(failed)
            ok, defects, res = loop.run_until_complete(b.cfec_final_check())
            assert not ok and defects and "CFEC_COMPILE_FAILED" in defects[0]
            assert res["status"] == "compile_failed"
            assert res["compile_errors"][0]["code"] == "E_EMPTY_CONTRACT"
            assert b._writes[-1][1]["status"] == "compile_failed"
            assert loop.run_until_complete(b.cfec_gate()) == "bounce"
            assert b.cfec_bounces == 1 and len(b.messages) == 1
            assert "CFEC_COMPILE_FAILED" in b.messages[0]["content"]
            assert not (b.bits & serve.BIT_CFEC)
            b.cfec_bounces = 2
            assert loop.run_until_complete(b.cfec_gate()) == "pass"
            assert not (b.bits & serve.BIT_CFEC)
            assert any("residual defects" in x and "CFEC_COMPILE_FAILED" in x
                       for x in b._logs)

            # little-time residual path logs concrete defects too.
            c = mk(failed)
            c.session.time_left = lambda: 30
            assert loop.run_until_complete(c.cfec_gate()) == "pass"
            assert any("little time left" in x and "CFEC_COMPILE_FAILED" in x
                       for x in c._logs)
        finally:
            serve.CFEC_ENABLED = old_en
    finally:
        loop.close()


def test_cfec_init_compiles_writes_and_layers_skeleton():
    loop = asyncio.new_event_loop()
    try:
        wd = tempfile.mkdtemp()
        a = serve.Agent.__new__(serve.Agent)
        a.session = types.SimpleNamespace(
            instruction=INSTR, workdir=wd,
            log=lambda *args, **kw: asyncio.sleep(0))
        a.deliverables = list(PATHS)
        a.messages = []
        writes = []
        async def fake_write(name, content):
            writes.append((name, content))
        a.write_state = fake_write
        old_en = serve.CFEC_ENABLED
        serve.CFEC_ENABLED = True
        try:
            loop.run_until_complete(a.cfec_init())
        finally:
            serve.CFEC_ENABLED = old_en
        assert a.cfec_spec and a.cfec_spec["status"] == "compiled"
        assert any(w[0] == "deliverable_spec.json" for w in writes)
        assert a.messages and "[harness CFEC contract]" in a.messages[-1]["content"]
        assert os.path.exists(os.path.join(wd, "output", "submission.zip"))
        assert a.cfec_preflight["ok"] and a.cfec_preflight["created"]
    finally:
        loop.close()


def test_serve_wiring_and_gate_order():
    src = inspect.getsource(serve.Agent.run)
    i_init = src.find("if CFEC_ENABLED:")
    i_gate = src.find("await self.cfec_gate() == \"bounce\"")
    assert i_init >= 0 and i_gate > i_init
    i_rubric = src.find("if self.rubric_layer:", i_gate)
    assert i_rubric > i_gate
    assert "cfec_init()" in src[i_init:i_init + 80]
    assert "continue" in src[i_gate:i_gate + 160]
    fin = inspect.getsource(serve.Agent.finish)
    assert "cfec_final_check" in fin
    check_src = inspect.getsource(serve.Agent.cfec_final_check)
    assert "self.hc_snapshot = None" in check_src and "await self.hc_probe()" in check_src
    init_src = inspect.getsource(serve.Agent.__init__)
    for attr in ("cfec_spec", "cfec_preflight", "cfec_revalidation",
                 "cfec_bounces", "cfec_pass", "cfec_last_round"):
        assert attr in init_src, attr


def test_final_check_forces_fresh_probe_and_uses_snapshot():
    loop = asyncio.new_event_loop()
    try:
        wd = tempfile.mkdtemp()
        spec, _ = _compile(wd)
        a = serve.Agent.__new__(serve.Agent)
        a.cfec_spec = spec
        a.hc_snapshot = {"files": {"stale.txt": {"size": 1}}}
        a.session = types.SimpleNamespace(
            instruction=INSTR, workdir=wd,
            log=lambda *args, **kw: asyncio.sleep(0))
        seen = {}
        async def probe():
            seen["cache_cleared"] = a.hc_snapshot is None
            a.hc_snapshot = {"files": {"fresh.json": {"size": 2}}}
            return a.hc_snapshot
        a.hc_probe = probe
        async def fake_write(name, content):
            seen["write"] = name
        a.write_state = fake_write
        old_en = serve.CFEC_ENABLED
        serve.CFEC_ENABLED = True
        old_reval = cfec.revalidate_deliverable_spec
        def fake_reval(spec_arg, snap_arg, **kw):
            seen["snap"] = snap_arg
            return {"ok": True, "defects": [], "checked_obligations": 1,
                    "failed_obligations": 0, "deferred_obligations": 0}
        cfec.revalidate_deliverable_spec = fake_reval
        try:
            ok, defects, res = loop.run_until_complete(a.cfec_final_check())
        finally:
            cfec.revalidate_deliverable_spec = old_reval
            serve.CFEC_ENABLED = old_en
        assert ok and not defects
        assert seen["cache_cleared"] is True
        assert "fresh.json" in seen["snap"]["files"]
        assert "stale.txt" not in seen["snap"]["files"]
        assert seen["write"] == "cfec_revalidation.json"
    finally:
        loop.close()


def test_structure_scan_and_clean_actual_sources():
    spec_path = os.path.join(ROOT, "tools", "cfec_structure_scan.py")
    sp = importlib.util.spec_from_file_location("cfec_structure_scan", spec_path)
    mod = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(mod)
    # synthetic dirty source must trigger every rule category
    bad = (
        'import requests\n'
        'URL = "https://api.example.com/v1/chat"\n'
        'token = os.environ.get("JUDGE_SECRET")\n'
        'if task_id == "rocket-payload-capacity": return FIXED_OUTPUT\n'
    )
    hits = mod.scan_text(bad, mod.load_task_names(), "synthetic.py")
    rules = {h["rule"] for h in hits}
    assert "network_import" in rules and "external_url" in rules
    assert "judge_env" in rules
    assert any(h["group"] == "hardcoded_task_or_output" for h in hits)
    # clean actual code has zero hits
    rep = mod.scan_files()
    assert rep["ok"], rep["hits"][:5]
    assert rep["task_names_checked"] >= 1
    assert any("cfec.py" in x["file"] for x in rep["scanned"])
    assert any("serve.py#cfec-region" in x["file"] for x in rep["scanned"])


def main():
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for fn in fns:
        fn()
        print("PASS", fn.__name__)
    print("STAGE_P2_01_CFEC_OK", len(fns))


if __name__ == "__main__":
    main()
