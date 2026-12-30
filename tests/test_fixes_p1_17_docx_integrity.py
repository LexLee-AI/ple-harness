"""P1-17: M6 rejects docx files that OOXML readers (python-docx/LibreOffice) cannot open."""
import io
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402

_NS = {"__name__": "hc_probe_test"}
exec(compile(serve.HC_PROBE_PY, "hc_probe.py", "exec"), _NS)  # noqa: S102
analyze_file = _NS["analyze_file"]


def _zip(parts):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, body in parts.items():
            z.writestr(name, body)
    return buf.getvalue()


def main():
    good = _zip({
        "[Content_Types].xml": "<Types/>",
        "_rels/.rels": "<Relationships/>",
        "word/document.xml": "<w:document xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\"><w:body><w:p><w:r><w:t>Hello memo body with enough characters to pass the forty char minimum check.</w:t></w:r></w:p></w:body></w:document>",
    })
    r = analyze_file("Memo.docx", good, "loose")
    assert r.get("docx_ok") is True and r.get("chars", 0) > 10, r

    # the batch H failure: valid zip + word/document.xml but no [Content_Types].xml / rels
    broken = _zip({"word/document.xml": "<w:document xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\"><w:body><w:p><w:r><w:t>text</w:t></w:r></w:p></w:body></w:document>"})
    rb = analyze_file("Memo.docx", broken, "loose")
    assert rb.get("docx_ok") is False and "Content_Types" in rb.get("docx_err", ""), rb

    # not even a zip (e.g. decode/encode text garbage)
    rn = analyze_file("Memo.docx", b"not a zip at all", "loose")
    assert rn.get("docx_ok") is False, rn

    spec = {"files": [{"name": "Memo.docx", "role": "memo"}]}
    snap_bad = {"files": {"memo.docx": rb}}
    defects = serve.validate_contract(spec, snap_bad)
    assert any(d.startswith("C_BAD_DOCX:") for d in defects), defects
    assert "C_BAD_DOCX" in serve.HC_FATAL_CODES
    snap_good = {"files": {"memo.docx": r}}
    defects_good = serve.validate_contract(spec, snap_good)
    assert not any(d.startswith(("C_BAD_DOCX:", "C_EMPTY_MEMO:")) for d in defects_good), defects_good
    print("ok")


if __name__ == "__main__":
    main()
