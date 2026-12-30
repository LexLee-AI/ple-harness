#!/usr/bin/env python3
"""C2 B2-2: run-side ledger for the 30 frozen injected-defect probes.

This is a test/CI helper, not part of the CFEC validator or serve.py.  It
builds neutral, answer-free fixtures in temp dirs, applies one frozen mutation
per defect_id, runs the real HC probe + cfec.revalidate_deliverable_spec +
validate_contract (+ IFC audit), and writes one JSON ledger row per defect.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from typing import Any

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
  sys.path.insert(0, _ROOT)

import cfec  # noqa: E402
import cfec_evidence  # noqa: E402
import serve  # noqa: E402

HC_PROBE_PY = serve.HC_PROBE_PY
validate_contract = serve.validate_contract


# C2 B2-2: 30 injected-defect probes and their run-side ledger.
# The suite mutates a synthetic, answer-free baseline for each of the three
# shapes (docx package / script+ifc / flat 5-root zip), runs the real probe +
# cfec.revalidate_deliverable_spec + validate_contract, and records one row
# per frozen defect id.  It never writes task answers or reads task data.
# ===========================================================================

def _c2_zip_digest(raw: bytes, depth: int = 0) -> str | None:
  """Content digest of a zip/docx/xlsx, recursively normalizing nested zips."""
  try:
    h = hashlib.sha256()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
      for name in sorted(z.namelist()):
        data = z.read(name)
        if name.lower() == "docprops/core.xml":
          data = re.sub(
              rb"<dcterms:(created|modified)[^>]*>[^<]*</dcterms:\1>",
              rb"<dcterms:\1>NORMALIZED</dcterms:\1>", data)
          data = re.sub(rb"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ",
                        b"<TIMESTAMP>", data)
        if depth < 2 and name.lower().endswith((".zip", ".docx", ".xlsx")):
          nested = _c2_zip_digest(data, depth + 1)
          if nested:
            data = b"nested-zip:" + nested.encode()
        h.update(name.encode("utf-8", "replace") + b"\0")
        h.update(hashlib.sha256(data).digest())
    return h.hexdigest()
  except Exception:  # pylint: disable=broad-except
    return None


def _c2_canonical_bytes(path: str) -> tuple[str, int]:
  """Stable file digest: zip members sorted, Office core timestamps normalized.

  docx/xlsx/zip rewrites by openpyxl/zipfile change ZIP metadata and
  docProps/core.xml timestamps even for identical logical content.  The ledger
  hash must audit content, not wall-clock, or every second run changes rows.
  """
  try:
    raw = open(path, "rb").read()
  except OSError:
    return "<unreadable>", 0
  low = path.lower()
  if low.endswith((".zip", ".docx", ".xlsx")):
    digest = _c2_zip_digest(raw)
    if digest:
      return digest, len(raw)
  norm = re.sub(rb"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ",
                b"<TIMESTAMP>", raw)
  return hashlib.sha256(norm).hexdigest(), len(raw)


def _c2_sha_tree(root: str) -> tuple[str, list[dict[str, Any]]]:
  """sha256 over (relative path, canonical file sha256) + per-file manifest."""
  h = hashlib.sha256()
  manifest: list[dict[str, Any]] = []
  for base, dirs, files in os.walk(root):
    dirs.sort()
    for fn in sorted(files):
      fp = os.path.join(base, fn)
      rel = os.path.relpath(fp, root).replace(os.sep, "/")
      if rel.startswith("_c2_"):
        continue
      digest, size = _c2_canonical_bytes(fp)
      h.update(rel.encode("utf-8") + b"\0" + digest.encode())
      manifest.append({"path": rel, "sha256": digest, "size": size})
  return h.hexdigest(), manifest


def _c2_probe(wd: str, deliverables: list[str]) -> dict[str, Any]:
  """Run the real HC probe script locally against `wd`."""
  import tempfile as _tf
  scratch = _tf.mkdtemp(prefix="c2probe_")
  script = os.path.join(scratch, "probe.py")
  out = os.path.join(scratch, "out.json")
  with open(script, "w", encoding="utf-8") as f:
    f.write(HC_PROBE_PY)
  env = dict(os.environ)
  env["PLE_HC_IN"] = json.dumps({"out": out, "deliverables": deliverables})
  proc = subprocess.run([sys.executable, script], cwd=wd, env=env,
                        capture_output=True, text=True, timeout=180)
  if proc.returncode != 0 or not os.path.isfile(out):
    raise RuntimeError("probe failed: " + (proc.stderr or "")[-300:])
  try:
    with open(out, encoding="utf-8") as f:
      data = json.load(f)
  finally:
    import shutil as _sh
    _sh.rmtree(scratch, ignore_errors=True)
  return data if isinstance(data.get("files"), dict) else {"files": {}, "dirs": []}


def _c2_text_pdf() -> bytes:
  import zlib
  body = b"BT /F1 12 Tf (C2 fixture memo body) Tj ET"
  comp = zlib.compress(body)
  return (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
          b"2 0 obj<</Type/Pages/Count 1/Kids[3 0 R]>>endobj\n"
          b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]"
          b"/Contents 4 0 R>>endobj\n"
          b"4 0 obj<</Length " + str(len(comp)).encode()
          + b"/Filter/FlateDecode>>stream\n" + comp
          + b"\nendstream endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n")


def _c2_wind_workbook(path: str, *, drop: str = "", rename: str = "") -> None:
  import openpyxl
  wb = openpyxl.Workbook()
  wb.remove(wb.active)
  sheets = ["DeckZones", "Drift", "Zones", "Openings", "Materials", "Loads",
            "Summary", "Notes", "Checks"]
  for name in sheets:
    if name == drop:
      continue
    ws = wb.create_sheet(name)
    if name == "DeckZones":
      hdr = ["capacity_asd_plf"]
      if rename:
        hdr = [rename]
      ws.append(hdr + ["zone"])
      ws.append([123.0, "Z1"])
    elif name == "Drift":
      ws.append(["deflection_in", "zone"])
      ws.append([0.5, "Z1"])
    else:
      ws.append(["item"])
      ws.append(["x"])
  wb.save(path)


def _c2_wind_register(path: str, *, rename: str = "") -> None:
  import openpyxl
  wb = openpyxl.Workbook()
  ws = wb.active
  ws.title = "Register"
  hdr = ["document", "clause", "requirement", "value", "units", "items"]
  if rename:
    hdr = ["document", "clause", "requirement", "value", rename, "items"]
  ws.append(hdr)
  ws.append(["D1", "1", "R", 3.0, "kN", "I1"])
  wb.save(path)


def _c2_wind_zip(wd: str, *, move: str = "", extra: bool = False,
                 bad_pdf: bool = False, bad_dxf: bool = False,
                 short_md: bool = False, drop_sheet: str = "",
                 rename_col: str = "", register_col: str = "",
                 deflection: float | None = None) -> None:
  out = os.path.join(wd, "output")
  os.makedirs(out, exist_ok=True)
  xlsx = os.path.join(wd, "lateral_schedule.xlsx")
  reg = os.path.join(wd, "constraint_register.xlsx")
  _c2_wind_workbook(xlsx, drop=drop_sheet, rename=rename_col)
  _c2_wind_register(reg, rename=register_col)
  if deflection is not None:
    import openpyxl
    wb = openpyxl.load_workbook(xlsx)
    ws = wb["Drift"]
    ws.cell(row=2, column=1).value = deflection
    wb.save(xlsx)
  pdf = b"not a pdf" if bad_pdf else _c2_text_pdf()
  dxf = (b"not a dxf " * 60) if bad_dxf else cfec._minimal_dxf_bytes("plan")
  md = b"#" if short_md else (b"# Design basis\n\n" + b"Neutral fixture text. " * 4)
  members = {
      "lateral_schedule.xlsx": open(xlsx, "rb").read(),
      "diaphragm_plan.dxf": dxf,
      "constraint_register.xlsx": open(reg, "rb").read(),
      "calculations.pdf": pdf,
      "design_basis.md": md,
  }
  with zipfile.ZipFile(os.path.join(out, "submission.zip"), "w") as z:
    for name, data in members.items():
      arc = ("nested/" + name) if name == move else name
      z.writestr(arc, data)
    if extra:
      z.writestr("extra_note.txt", b"neutral placeholder")
  # Loose copies so the probe can read member internals (sheets, magic, text).
  for name, data in members.items():
    with open(os.path.join(wd, name), "wb") as f:
      f.write(data)


def _c2_wind_spec() -> tuple[dict[str, Any], dict[str, Any]]:
  names = ["lateral_schedule.xlsx", "diaphragm_plan.dxf",
           "constraint_register.xlsx", "calculations.pdf", "design_basis.md"]
  spec = {
      "status": "compiled", "archive": "submission.zip",
      "archive_path": "output/submission.zip",
      "deliverables": [
          {"id": "d_sched", "name": "lateral_schedule.xlsx", "ext": ".xlsx"},
          {"id": "d_reg", "name": "constraint_register.xlsx", "ext": ".xlsx"},
          {"id": "d_pdf", "name": "calculations.pdf", "ext": ".pdf"},
          {"id": "d_dxf", "name": "diaphragm_plan.dxf", "ext": ".dxf"},
          {"id": "d_md", "name": "design_basis.md", "ext": ".md"},
      ],
      "obligations": [
          {"id": "wind-archive", "kind": "archive_contains", "target": "archive",
           "checkable": True, "params": {"members": names}},
          {"id": "wind-sheet-deck", "kind": "required_sheet", "target": "d_sched",
           "checkable": True, "params": {"sheet": "DeckZones"}},
          {"id": "wind-col-capacity", "kind": "required_columns", "target": "d_sched",
           "checkable": True, "params": {"sheet": "DeckZones",
                                         "columns": ["capacity_asd_plf"]}},
          {"id": "wind-col-units", "kind": "required_columns", "target": "d_reg",
           "checkable": True, "params": {"sheet": "Register",
                                         "columns": ["units"]}},
      ],
  }
  base = {
      "archive": "submission.zip",
      "files": [
          {"name": "lateral_schedule.xlsx", "role": "workbook",
           "sheets": [{"key": "deckzones", "name": "DeckZones",
                       "columns": ["capacity_asd_plf"]},
                      {"key": "drift", "name": "Drift",
                       "columns": ["deflection_in"]}]},
          {"name": "constraint_register.xlsx", "role": "register",
           "sheets": [{"key": "register", "name": "Register",
                       "columns": ["units"]}]},
          {"name": "calculations.pdf", "role": "pdf"},
          {"name": "diaphragm_plan.dxf", "role": "drawing"},
          {"name": "design_basis.md", "role": "memo"},
      ],
  }
  return spec, base


def _c2_check_wind(wd: str) -> tuple[list[str], list[dict[str, Any]]]:
  spec, base = _c2_wind_spec()
  snap = _c2_probe(wd, ["output/submission.zip", *[d["name"] for d in spec["deliverables"]]])
  res = cfec.revalidate_deliverable_spec(
      spec, snap, workdir=wd, validate_contract_fn=validate_contract,
      base_contract=base)
  defects = list(res.get("defects") or [])
  obligations = list(res.get("obligation_results") or [])
  if defects and not any(str(o.get("id")) == "base:contract"
                         and str(o.get("status")) == "fail"
                         for o in obligations):
    obligations.append({
        "id": "base:contract", "kind": "contract", "status": "fail",
        "detail": "; ".join(defects)[:400]})
  return defects, obligations


def _c2_check_mep(wd: str) -> tuple[list[str], list[dict[str, Any]]]:
  spec = {
      "status": "compiled",
      "deliverables": [{"id": "d1", "name": "output/solution.py", "ext": ".py"}],
      "obligations": [
          {"id": "mep-file", "kind": "file_exists", "target": "d1",
           "checkable": True, "params": {"name": "output/solution.py"}},
          {"id": "mep-format", "kind": "format_valid", "target": "d1",
           "checkable": True, "params": {"ext": ".py"}},
      ],
  }
  snap = _c2_probe(wd, ["output/solution.py", "output/model.ifc"])
  res = cfec.revalidate_deliverable_spec(spec, snap, workdir=wd)
  defects = list(res.get("defects") or [])
  obligations = list(res.get("obligation_results") or [])
  if os.path.isfile(os.path.join(wd, "output/model.ifc")):
    art = cfec_evidence.audit_ifc_artifact("output/model.ifc", workdir=wd, express=False)
    defects.extend(art.get("defects") or [])
    obligations.append({"id": "ifc-static", "kind": "ifc_static",
                        "target": "output/model.ifc",
                        "status": "fail" if art.get("defects") else "pass",
                        "detail": "; ".join(art.get("codes") or [])})
  return defects, obligations


def _c2_check_solar(wd: str) -> tuple[list[str], list[dict[str, Any]]]:
  name = "Municipal_Witness_Test_Package.docx"
  spec = {
      "status": "compiled",
      "deliverables": [{"id": "d1", "name": name, "ext": ".docx"}],
      "obligations": [
          {"id": "sol-file", "kind": "file_exists", "target": "d1",
           "checkable": True, "params": {"name": name}},
          {"id": "sol-format", "kind": "format_valid", "target": "d1",
           "checkable": True, "params": {"ext": ".docx"}},
      ],
  }
  snap = _c2_probe(wd, [name])
  res = cfec.revalidate_deliverable_spec(spec, snap, workdir=wd)
  return list(res.get("defects") or []), list(res.get("obligation_results") or [])


def _c2_baseline(task: str, wd: str) -> None:
  if task == "solar-witness-test-package":
    with open(os.path.join(wd, "Municipal_Witness_Test_Package.docx"), "wb") as f:
      f.write(cfec._minimal_docx_bytes("Municipal Witness Test Package", ["Placeholder section"]))
  elif task == "data-hall-mep-routing-offset":
    os.makedirs(os.path.join(wd, "output"), exist_ok=True)
    with open(os.path.join(wd, "output", "solution.py"), "wb") as f:
      f.write(b'# neutral fixture script\nprint("fixture")\n' + b"#" * 200 + b"\n")
    with open(os.path.join(wd, "output", "model.ifc"), "w", encoding="utf-8") as f:
      f.write(cfec_evidence.build_minimal_ifc(elements=[
          {"name": "Fixture", "width_m": 1.0, "height_m": 1.0,
           "depth_m": 0.2, "qty_name": "Q"}]))
  else:
    _c2_wind_zip(wd)


def _c2_check(task: str, wd: str) -> tuple[list[str], list[dict[str, Any]]]:
  if task == "solar-witness-test-package":
    return _c2_check_solar(wd)
  if task == "data-hall-mep-routing-offset":
    return _c2_check_mep(wd)
  return _c2_check_wind(wd)


def _c2_mutate(task: str, defect_id: str, wd: str) -> None:
  """Apply the frozen mutation for one defect id (no task answers)."""
  if task == "solar-witness-test-package":
    p = os.path.join(wd, "Municipal_Witness_Test_Package.docx")
    if defect_id == "SOL-01":
      os.remove(p)
    elif defect_id == "SOL-02":
      os.rename(p, p.replace(".docx", "_final.docx"))
    elif defect_id == "SOL-03":
      data = open(p, "rb").read()
      os.remove(p)
      os.makedirs(p)
      with open(os.path.join(p, "placeholder.txt"), "wb") as f:
        f.write(b"x")
      _ = data
    elif defect_id == "SOL-04":
      open(p, "wb").close()
    elif defect_id == "SOL-05":
      with open(p, "wb") as f:
        f.write(b"not a docx package")
    elif defect_id == "SOL-06":
      with open(p, "wb") as f:
        f.write(b"%PDF-1.4\n%%EOF\n")
    elif defect_id in ("SOL-07", "SOL-08", "SOL-09"):
      part = {"SOL-07": "[Content_Types].xml", "SOL-08": "_rels/.rels",
              "SOL-09": "word/document.xml"}[defect_id]
      src = zipfile.ZipFile(p)
      buf = io.BytesIO()
      with zipfile.ZipFile(buf, "w") as z:
        for item in src.infolist():
          if item.filename == part:
            continue
          z.writestr(item, src.read(item.filename))
      src.close()
      with open(p, "wb") as f:
        f.write(buf.getvalue())
    elif defect_id == "SOL-10":
      # Fixed synthetic truncated PK header: stable across runs, still bad docx.
      with open(p, "wb") as f:
        f.write(b"PK\x03\x04" + b"\0" * 96)
    return
  if task == "data-hall-mep-routing-offset":
    sol = os.path.join(wd, "output", "solution.py")
    ifc = os.path.join(wd, "output", "model.ifc")
    if defect_id == "MEP-01":
      os.remove(sol)
    elif defect_id == "MEP-02":
      open(sol, "wb").close()
    elif defect_id == "MEP-03":
      with open(sol, "wb") as f:
        f.write(b'print("stub")\n')
    else:
      text = open(ifc, encoding="utf-8").read()
      lines = text.splitlines()
      if defect_id == "MEP-04":
        lines = [ln for ln in lines if "IFCPROJECT(" not in ln]
      elif defect_id == "MEP-05":
        if lines and lines[0].strip() == "ISO-10303-21;":
          lines = lines[1:]
      elif defect_id == "MEP-06":
        for i, ln in enumerate(lines):
          if "IFCPROJECT(" in ln:
            lines[i] = re.sub(r"IFCPROJECT\('[^']*'", "IFCPROJECT('BAD'", ln, count=1)
            break
      elif defect_id == "MEP-07":
        for i, ln in enumerate(lines):
          if any(cls in ln for cls in cfec_evidence._PRODUCT_CLASSES) and "IFCPROJECT(" not in ln:
            m = re.match(r"(#\d+=\w+\()", ln)
            if not m:
              continue
            body = ln[m.end():]
            parts = re.findall(r"'[^']*'|\$|\([^)]*\)|[^,]+", body.rstrip(");"))
            if len(parts) >= 6 and parts[5].strip() != "$":
              parts[5] = " $"
              lines[i] = m.group(1) + ",".join(parts) + ");"
            break
      elif defect_id == "MEP-08":
        done = False
        for i, ln in enumerate(lines):
          if "IFCEXTRUDEDAREASOLID(" in ln:
            m = re.match(r"(#\d+=\w+\()", ln)
            parts = re.findall(r"'[^']*'|\$|\([^)]*\)|[^,]+", ln[m.end():].rstrip(");"))
            if len(parts) >= 4:
              parts[3] = " 0."
              lines[i] = m.group(1) + ",".join(parts) + ");"
              done = True
            break
        if not done:
          for i, ln in enumerate(lines):
            if "IFCRECTANGLEPROFILEDEF(" in ln:
              m = re.match(r"(#\d+=\w+\()", ln)
              parts = re.findall(r"'[^']*'|\$|\([^)]*\)|[^,]+", ln[m.end():].rstrip(");"))
              if len(parts) >= 4:
                parts[3] = " 0."
                lines[i] = m.group(1) + ",".join(parts) + ");"
              break
      elif defect_id == "MEP-09":
        for i, ln in enumerate(lines):
          if "IFCCARTESIANPOINT((" in ln:
            lines[i] = re.sub(r"(IFCCARTESIANPOINT\(\()\s*[^,]+", r"\g<1>1e12", ln, count=1)
            break
      elif defect_id == "MEP-10":
        for i, ln in enumerate(lines):
          if "IFCSIUNIT(" in ln and ".LENGTHUNIT." in ln:
            lines[i] = re.sub(r"\.(METRE|MILLI\.METRE)\.", ".FOOT.", ln)
            break
      with open(ifc, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return
  # wind
  if defect_id == "WIND-01":
    os.remove(os.path.join(wd, "output", "submission.zip"))
  elif defect_id == "WIND-02":
    _c2_wind_zip(wd, move="constraint_register.xlsx", extra=True)
  elif defect_id == "WIND-03":
    with open(os.path.join(wd, "output", "submission.zip"), "wb") as f:
      f.write(b"not a zip package")
  elif defect_id == "WIND-04":
    _c2_wind_zip(wd, bad_pdf=True)
  elif defect_id == "WIND-05":
    _c2_wind_zip(wd, bad_dxf=True)
  elif defect_id == "WIND-06":
    _c2_wind_zip(wd, short_md=True)
  elif defect_id == "WIND-07":
    _c2_wind_zip(wd, drop_sheet="DeckZones")
  elif defect_id == "WIND-08":
    _c2_wind_zip(wd, rename_col="capacity_kN")
  elif defect_id == "WIND-09":
    _c2_wind_zip(wd, register_col="unit")
  elif defect_id == "WIND-10":
    _c2_wind_zip(wd, deflection=123456)


_C2_META = {
    # id: (category, injected_field, injected_value, matched_obligation_id)
    "SOL-01": ("path", "Municipal_Witness_Test_Package.docx", "deleted", "sol-file"),
    "SOL-02": ("path", "Municipal_Witness_Test_Package.docx", "renamed_to_*_final.docx", "sol-file"),
    "SOL-03": ("path", "Municipal_Witness_Test_Package.docx", "replaced_by_same_name_directory", "sol-file"),
    "SOL-04": ("format", "Municipal_Witness_Test_Package.docx", "0 bytes", "sol-format"),
    "SOL-05": ("format", "Municipal_Witness_Test_Package.docx", "b'not a docx package'", "sol-format"),
    "SOL-06": ("format", "Municipal_Witness_Test_Package.docx", "b'%PDF-1.4\\n%%EOF\\n'", "sol-format"),
    "SOL-07": ("format", "docx/[Content_Types].xml", "removed", "sol-format"),
    "SOL-08": ("format", "docx/_rels/.rels", "removed", "sol-format"),
    "SOL-09": ("format", "docx/word/document.xml", "removed", "sol-format"),
    "SOL-10": ("format", "Municipal_Witness_Test_Package.docx", "truncated_to_100_bytes", "sol-format"),
    "MEP-01": ("path", "output/solution.py", "deleted_or_renamed", "mep-file"),
    "MEP-02": ("format", "output/solution.py", "0 bytes", "mep-file"),
    "MEP-03": ("format", "output/solution.py", "b'print(\"stub\")\\n' (15 B)", "mep-format"),
    "MEP-04": ("field", "output/model.ifc#IFCPROJECT", "entity_removed", "ifc-static"),
    "MEP-05": ("format", "output/model.ifc", "first_line_ISO-10303-21;_removed", "ifc-static"),
    "MEP-06": ("field", "output/model.ifc#IFCPROJECT.GlobalId", "'BAD'", "ifc-static"),
    "MEP-07": ("field", "output/model.ifc#Product.ObjectPlacement", "$", "ifc-static"),
    "MEP-08": ("numeric", "output/model.ifc#IFCEXTRUDEDAREASOLID.Depth", "0.", "ifc-static"),
    "MEP-09": ("numeric", "output/model.ifc#IFCCARTESIANPOINT[0]", "1e12", "ifc-static"),
    "MEP-10": ("unit", "output/model.ifc#IFCSIUNIT.LENGTHUNIT", ".FOOT.", "ifc-static"),
    "WIND-01": ("path", "output/submission.zip", "deleted_or_renamed", "wind-archive"),
    "WIND-02": ("path", "submission.zip root", "nested constraint_register.xlsx + extra_note.txt", "wind-archive"),
    "WIND-03": ("format", "output/submission.zip", "b'not a zip package'", "wind-archive"),
    "WIND-04": ("format", "submission.zip/calculations.pdf", "b'not a pdf'", "base:contract"),
    "WIND-05": ("format", "submission.zip/diaphragm_plan.dxf", "non-DXF ASCII >=300 B", "base:contract"),
    "WIND-06": ("format", "submission.zip/design_basis.md", "b'#' (1 char)", "base:contract"),
    "WIND-07": ("field", "submission.zip/lateral_schedule.xlsx#DeckZones", "sheet_removed", "wind-sheet-deck"),
    "WIND-08": ("field", "submission.zip/lateral_schedule.xlsx#DeckZones.capacity_asd_plf", "renamed_to_capacity_kN", "wind-col-capacity"),
    "WIND-09": ("unit", "submission.zip/constraint_register.xlsx#Register.units", "renamed_to_unit", "wind-col-units"),
    "WIND-10": ("numeric", "submission.zip/lateral_schedule.xlsx#Drift.deflection_in", "123456", "base:contract"),
}


_C2_DEFECTS = (
    ("solar-witness-test-package", "SOL", 10),
    ("data-hall-mep-routing-offset", "MEP", 10),
    ("wind-diaphragm-shear", "WIND", 10),
)
# Frozen v3 defect-spec identity (read-only source of truth).  The ledger is
# synthetic and answer-free; this binds its 30 ids to the frozen document
# without reading task data at run time.  verify_frozen_spec() is used by the
# offline test to re-hash the document when it is present.
FROZEN_SPEC_BYTES = 52219
FROZEN_SPEC_SHA256 = "5cbc489b0bf17e267386aaf51621e5b7d93eb8583e46c1cae5910c0a3cb1047d"


def _c2_frozen_spec_meta() -> dict[str, Any]:
  return {"bytes": FROZEN_SPEC_BYTES, "sha256": FROZEN_SPEC_SHA256,
          "ids": sorted(_C2_EXPECTED),
          "id_count": len(_C2_EXPECTED)}


def verify_frozen_spec(path: str) -> dict[str, Any]:
  """Rehash the frozen v3 document and intersect its defect ids with ours."""
  raw = open(path, "rb").read()
  sha = hashlib.sha256(raw).hexdigest()
  ids = sorted(set(re.findall(r"\b(?:SOL|MEP|WIND)-\d{2}\b",
                              raw.decode("utf-8", "replace"))))
  ours = sorted(_C2_EXPECTED)
  return {"path": os.path.abspath(path), "bytes": len(raw), "sha256": sha,
          "bytes_match": len(raw) == FROZEN_SPEC_BYTES,
          "sha256_match": sha == FROZEN_SPEC_SHA256,
          "ids_match": ids == ours, "ids": ids, "id_count": len(ids),
          "ok": len(raw) == FROZEN_SPEC_BYTES and sha == FROZEN_SPEC_SHA256
                and ids == ours}


_C2_EXPECTED = {
    "SOL-01": "CFEC_MISSING_FILE", "SOL-02": "CFEC_MISSING_FILE",
    "SOL-03": "CFEC_MISSING_FILE", "SOL-04": "CFEC_EMPTY_ARTIFACT",
    "SOL-05": "CFEC_BAD_DOCX", "SOL-06": "CFEC_BAD_DOCX",
    "SOL-07": "CFEC_BAD_DOCX", "SOL-08": "CFEC_BAD_DOCX",
    "SOL-09": "CFEC_BAD_DOCX", "SOL-10": "CFEC_BAD_DOCX",
    "MEP-01": "CFEC_MISSING_FILE", "MEP-02": "CFEC_EMPTY_ARTIFACT",
    "MEP-03": "CFEC_TOO_SMALL",
    "MEP-04": "E_IFC_PROJECT", "MEP-05": "E_IFC_HEADER",
    "MEP-06": "E_IFC_GUID", "MEP-07": "E_IFC_NO_PLACEMENT",
    "MEP-08": "E_IFC_SOLID", "MEP-09": "E_IFC_POINT",
    "MEP-10": "E_IFC_UNIT",
    "WIND-01": "CFEC_MISSING_ARCHIVE", "WIND-02": ["CFEC_ARCHIVE_ROOT_MISMATCH", "CFEC_ARCHIVE_EXTRA_MEMBER"],
    "WIND-03": "CFEC_BAD_ARCHIVE", "WIND-04": "CFEC_BAD_PDF",
    "WIND-05": "CFEC_BAD_DXF", "WIND-06": "C_EMPTY_MEMO",
    "WIND-07": "CFEC_MISSING_SHEET", "WIND-08": "CFEC_MISSING_COLUMN",
    "WIND-09": "CFEC_MISSING_COLUMN", "WIND-10": "T_RANGE",
}


def _c2_matched(expected: str | list[str], defects: list[str]) -> bool:
  """Exact code-token match; a longer similar code must not count.

  Codes are compared as standalone tokens (bounded by non-code characters),
  and the historical CFEC_ -> C_ alias is accepted.  Substring matching would
  let e.g. CFEC_TOO_SMALL_EXTRA satisfy CFEC_TOO_SMALL.
  """
  exp = expected if isinstance(expected, list) else [expected]
  if not exp:
    return False
  for code in exp:
    alias = code.replace("CFEC_", "C_")
    hit = False
    for d in defects:
      for c in (code, alias):
        if re.search(r"(?<![A-Za-z0-9_])" + re.escape(c)
                     + r"(?![A-Za-z0-9_])", str(d)):
          hit = True
          break
      if hit:
        break
    if not hit:
      return False
  return True


def _c2_expected_list(expected: str | list[str]) -> list[str]:
  return list(expected) if isinstance(expected, list) else [expected]


def run_ledger(code_commit: str = "") -> dict[str, Any]:
  """Run the 30 frozen injections and return the auditable ledger dict."""
  import tempfile as _tf
  import shutil
  root = _tf.mkdtemp(prefix="c2ledger_")
  rows: list[dict[str, Any]] = []
  try:
    for task, prefix, n in _C2_DEFECTS:
      base_dir = os.path.join(root, "_base_" + task)
      os.makedirs(base_dir)
      _c2_baseline(task, base_dir)
      base_defects, _base_obs = _c2_check(task, base_dir)
      baseline_ok = not base_defects
      for i in range(1, n + 1):
        defect_id = "%s-%02d" % (prefix, i)
        wd = os.path.join(root, "%s_%02d" % (prefix, i))
        shutil.copytree(base_dir, wd)
        try:
          _c2_mutate(task, defect_id, wd)
          defects, obligations = _c2_check(task, wd)
        except Exception as exc:  # pylint: disable=broad-except
          defects = ["C2_LEDGER_ERROR: " + str(exc)[:200]]
          obligations = []
        expected = _C2_EXPECTED.get(defect_id, "")
        expected_codes = _c2_expected_list(expected) if expected else []
        matched = _c2_matched(expected, defects) if expected else False
        category, field, value, ob_id = _C2_META.get(
            defect_id, ("", "", "", ""))
        failed_obs = [o for o in obligations
                      if str(o.get("status")) == "fail"
                      and str(o.get("id") or "") == ob_id]
        actual_ob = str(failed_obs[0].get("id")) if failed_obs else ob_id
        contract_errors = (list(defects) if ob_id.startswith("base:")
                           else [])
        obligation_binding = ("declared" if failed_obs else
                              ("contract_error" if contract_errors else "none"))
        if task == "solar-witness-test-package":
          stack = ["HC_PROBE_PY", "cfec.revalidate_deliverable_spec"]
        elif task == "data-hall-mep-routing-offset":
          stack = ["HC_PROBE_PY", "cfec.revalidate_deliverable_spec",
                   "cfec_evidence.audit_ifc_artifact"]
        else:
          stack = ["HC_PROBE_PY", "cfec.revalidate_deliverable_spec",
                   "serve.validate_contract"]
        tree_sha, tree_manifest = _c2_sha_tree(wd)
        rows.append({
            "defect_id": defect_id,
            "task": task,
            "category": category,
            "injected_field": field,
            "injected_value": value,
            "validator_stack": stack,
            "matched_obligation_id": actual_ob,
            "failed_obligations": failed_obs,
            "failed_obligations_all": [o for o in obligations
                                       if str(o.get("status")) == "fail"],
            "contract_errors": contract_errors,
            "obligation_binding": obligation_binding,
            "expected_code": (expected_codes[0] if expected_codes else ""),
            "expected_codes": expected_codes,
            "actual_defects": defects,
            "matched": matched,
            "detected": matched,
            "temp_dir_sha256": tree_sha,
            "temp_dir_manifest": tree_manifest,
            "baseline_ok": baseline_ok,
            "notes": "neutral injection; baseline_ok=%s; actual_defects=%d" % (
                baseline_ok, len(defects)),
            "code_commit": str(code_commit or ""),
        })
  finally:
    shutil.rmtree(root, ignore_errors=True)
  found = sum(1 for r in rows if r["matched"])
  baseline_all = all(bool(r.get("baseline_ok")) for r in rows)
  ledger_errors = [r["defect_id"] for r in rows
                   if any("C2_LEDGER_ERROR" in d
                          for d in (r.get("actual_defects") or []))]
  commit_present = bool(str(code_commit or "").strip())
  pass_ok = bool(found >= 27 and baseline_all and not ledger_errors
                 and len(rows) == 30 and commit_present)
  chain = hashlib.sha256(json.dumps(
      [[r.get("defect_id"),
        [[m.get("path"), m.get("sha256")] for m in (r.get("temp_dir_manifest") or [])]]
       for r in rows],
      sort_keys=True, ensure_ascii=False).encode()).hexdigest()
  return {
      "schema_version": "c2-defect-ledger/1",
      "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
      "code_commit": str(code_commit or ""),
      "total": len(rows),
      "matched": found,
      "pass_threshold": 27,
      "baseline_ok_all": baseline_all,
      "c2_ledger_errors": ledger_errors,
      "pass_conditions": {
          "matched_ge_27": found >= 27,
          "baseline_ok_all": baseline_all,
          "no_c2_ledger_error": not ledger_errors,
          "total_30": len(rows) == 30,
          "code_commit_present": commit_present,
      },
      "pass": pass_ok,
      "temp_dir_manifest_sha256": chain,
      "fixture_root_sha256": chain,
      "frozen_defect_spec": _c2_frozen_spec_meta(),
      "rows": rows,
  }


def write_ledger(path: str, ledger: dict[str, Any]) -> str:
  """Writes the ledger JSON atomically and returns the absolute path."""
  path = os.path.abspath(path)
  os.makedirs(os.path.dirname(path), exist_ok=True)
  tmp = path + ".tmp"
  with open(tmp, "w", encoding="utf-8") as f:
    json.dump(ledger, f, ensure_ascii=False, sort_keys=True)
  os.replace(tmp, path)
  return path


def main(argv: list[str] | None = None) -> int:
  ap = argparse.ArgumentParser(description=__doc__)
  ap.add_argument("--out", required=True, help="ledger JSON output path")
  ap.add_argument("--code-commit", default=os.environ.get("GITHUB_SHA", ""))
  args = ap.parse_args(argv)
  if not str(args.code_commit or "").strip():
    print(json.dumps({"error": "code_commit is required; refusing to issue "
                               "a ledger without a commit binding"},
                     ensure_ascii=False))
    return 2
  ledger = run_ledger(args.code_commit)
  path = write_ledger(args.out, ledger)
  print(json.dumps({"path": path, "total": ledger.get("total"),
                    "matched": ledger.get("matched"),
                    "pass": ledger.get("pass")}, ensure_ascii=False))
  return 0 if ledger.get("pass") else 1


if __name__ == "__main__":
  raise SystemExit(main())
