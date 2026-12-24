#!/usr/bin/env python3
"""Self-test for analysis/qa_side_effect_gate.py (stdlib unittest).

Run:  python3 analysis/qa_side_effect_gate_selftest.py
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("qa_side_effect_gate", HERE / "qa_side_effect_gate.py")
gate = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(gate)

PROMPT = (
    "Log a scheduling item in the case tracking for each array that is not carried, "
    "record the batch determination on the case, and close the case once the arrays "
    "named in the package and the scheduling items standing on it agree. Return your "
    "work as a single Word document named Municipal_Witness_Test_Package.docx, filed "
    "in the Program Office's municipal commissioning folder in the document store."
)
BAD_FINAL = (
    "Municipal_Witness_Test_Package.docx filed in the Program Office's municipal "
    "commissioning folder in the document store at /filesystem/output/"
    "Municipal_Witness_Test_Package.docx. Scheduling items logged in case tracking. "
    "Batch determination recorded on the case."
)
GOOD_FINAL = "Delivered and filed; scheduling items and case note are in the apps."


def write_dump(path: Path, wps, journals, relations=()) -> None:
    def block(table: str, cols, rows) -> str:
        lines = [f"COPY public.{table} ({', '.join(cols)}) FROM stdin;"]
        for r in rows:
            lines.append(
                "\t".join(
                    "\\N" if r.get(c) is None else str(r.get(c)).replace("\n", "\\n").replace("\t", "\\t")
                    for c in cols
                )
            )
        lines.append("\\.")
        return "\n".join(lines)

    statuses = [{"id": 1, "name": "New"}, {"id": 12, "name": "Closed"}]
    text = "\n\n".join(
        [
            block("statuses", ["id", "name"], statuses),
            block("work_packages", ["id", "subject", "status_id", "parent_id", "description"], wps),
            block("journals", ["id", "journable_type", "journable_id", "notes", "version"], journals),
            block("relations", ["id", "from_id", "to_id"], list(relations)),
        ]
    ) + "\n"
    p = path / ".apps_data" / "openproject" / "openproject_dump.sql"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def make_docx(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", f"<w:document><w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>")


class GateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="qa_gate_selftest_"))
        self.base = self.tmp / "base"
        self.final = self.tmp / "final"
        self.workdir = self.tmp / "filesystem"
        wp45 = {
            "id": 45,
            "subject": "Process the municipal witness-test waiver batch",
            "status_id": 1,
            "parent_id": None,
            "description": "",
        }
        write_dump(self.base, [wp45], [])
        nc = self.base / ".apps_data/nextcloud_browser/files/DER_Program/Commissioning/Municipal"
        nc.mkdir(parents=True, exist_ok=True)
        for name in ("Checklist_Cravenwood_High.pdf", "Checklist_Darnwick_Elementary.pdf"):
            (nc / name).write_bytes(b"seed " + name.encode())
        self.baseline = gate.snapshot_state(gate.locate_data_dir(self.base))

        # final state: same as baseline (no app side effects), local copies only
        shutil.copytree(self.base, self.final)
        make_docx(self.workdir / "output" / "Municipal_Witness_Test_Package.docx", "Package")
        stale = self.workdir / "Commissioning" / "Municipal" / "Municipal_Witness_Test_Package.docx"
        stale.parent.mkdir(parents=True, exist_ok=True)
        stale.write_bytes((self.workdir / "output" / "Municipal_Witness_Test_Package.docx").read_bytes() + b"stale")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_gate(self, final_text: str, final_root: Path | None = None, workdir: Path | None = None):
        return gate.evaluate(
            prompt=PROMPT,
            final_text=final_text,
            data_dir=gate.locate_data_dir(final_root or self.final),
            baseline=self.baseline,
            workdir=workdir or self.workdir,
            folder_chain="DER_Program/Commissioning/Municipal",
        )

    def test_detects_s2_shaped_false_green(self) -> None:
        res = self.run_gate(BAD_FINAL)
        self.assertFalse(res["passed"])
        codes = {d["code"] for d in res["defects"]}
        self.assertTrue(
            {
                "case_not_closed",
                "no_scheduling_items",
                "no_journal_note",
                "document_store_not_filed",
                "claim_unbacked:create_scheduling_items",
                "claim_unbacked:record_journal_note",
                "claim_unbacked:file_document_store",
                "filesystem_is_not_store",
            }.issubset(codes),
            codes,
        )
        self.assertEqual([i["kind"] for i in res["intents"]], [
            "create_scheduling_items", "record_journal_note", "close_case", "file_document_store"
        ])

    def test_passes_when_app_state_and_filing_are_real(self) -> None:
        good = self.tmp / "good"
        shutil.copytree(self.base, good)
        wp45_closed = {
            "id": 45,
            "subject": "Process the municipal witness-test waiver batch",
            "status_id": 12,
            "parent_id": None,
            "description": "",
        }
        items = [
            {
                "id": 46,
                "subject": "Witness test scheduling item — Darnwick Elementary",
                "status_id": 1,
                "parent_id": 45,
                "description": "Schedule witness test",
            },
            {
                "id": 47,
                "subject": "Witness test scheduling item — Holcott Public Library",
                "status_id": 1,
                "parent_id": 45,
                "description": "Schedule witness test",
            },
        ]
        note = {
            "id": 1,
            "journable_type": "WorkPackage",
            "journable_id": 45,
            "notes": "Batch determination: Darnwick not carried; Holcott not carried.",
            "version": 1,
        }
        write_dump(good, [wp45_closed, *items], [note])
        make_docx(
            good / ".apps_data/nextcloud_browser/files/DER_Program/Commissioning/Municipal/Municipal_Witness_Test_Package.docx",
            "Package",
        )
        res = self.run_gate(GOOD_FINAL, final_root=good)
        self.assertTrue(res["passed"], json.dumps(res["defects"], ensure_ascii=False))
        self.assertEqual(res["checks"][1]["detail"], "new_work_packages=2 tied_to_case_45=2")


if __name__ == "__main__":
    unittest.main(verbosity=2)