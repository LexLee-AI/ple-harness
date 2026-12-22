import json, os, subprocess, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve

DXF = ("999\n" + "P" * 180 + "\n0\nSECTION\n2\nENTITIES\n0\nLINE\n8\n{layer}\n10\n0\n20\n0\n11\n1\n21\n1\n0\nENDSEC\n0\nEOF\n")


def test_dxf_structure_counts_entities_per_layer():
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.writestr("plan.dxf", DXF.format(layer="S-FRAMING") + DXF.format(layer="S-DECK").replace("SECTION", "X"))
        out = os.path.join(d, "snap.json")
        env = dict(os.environ, PLE_HC_IN=json.dumps({"out": out, "deliverables": ["submission.zip"]}))
        r = subprocess.run([sys.executable, "-c", serve.HC_PROBE_PY], cwd=d, env=env,
                           capture_output=True, text=True, timeout=180)
        assert r.returncode == 0, r.stderr[-300:]
        e = json.load(open(out))["files"]["plan.dxf"]
        assert e["dxf_ok"] and e["dxf_layers"].get("S-FRAMING") == 1 and e["dxf_layers"].get("S-DECK") == 1, e


def test_roof_drawing_requires_s_framing_entities():
    base = {"files": {
        "submission.zip": {"size": 5000, "zip_ok": True},
        "deck_design.xlsx": {"size": 5000, "sheets": [{"name": "Drifts", "key": "drifts", "cols": {}}]},
        "roof_deck_plan.dxf": {"size": 300, "dxf_ok": True, "dxf_entities": 2, "dxf_texts": 0,
                               "dxf_layers": {"S-DECK": 2}}}}
    spec = {"archive": "submission.zip", "files": [{"name": "roof_deck_plan.dxf", "role": "drawing"}]}
    d = serve.validate_contract(spec, base)
    assert any(x.startswith("T_REF:") and "S-FRAMING" in x for x in d), d
    base["files"]["roof_deck_plan.dxf"]["dxf_layers"] = {"S-DECK": 1, "S-FRAMING": 1}
    assert not any("S-FRAMING" in x for x in serve.validate_contract(spec, base))
    # non-roof task (no drifts sheet) is not gated on S-FRAMING
    base["files"]["deck_design.xlsx"]["sheets"] = [{"name": "Data", "key": "data", "cols": {}}]
    base["files"]["roof_deck_plan.dxf"]["dxf_layers"] = {"S-DECK": 2}
    assert not any("S-FRAMING" in x for x in serve.validate_contract(spec, base))


if __name__ == "__main__":
    test_dxf_structure_counts_entities_per_layer(); test_roof_drawing_requires_s_framing_entities(); print("ok")
