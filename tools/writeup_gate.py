#!/usr/bin/env python3
"""writeup_gate.py — pre-submit gate for the Kaggle Writeup (Stage 1 full-marks contract, #4 7872320014).

Offline and deterministic; ci-unit runs it on the repo tree through tests/test_writeup_gate.py.

  W1  word budget    Project Description <= 2000 words INCLUDING the 40-char SHA line, and the
                     WRITEUP body counting its H1 also stays <= 2000.
  W2  pack sync      the KAGGLE_PACK.md §4 description block == WRITEUP.md body minus the H1
                     (exactly what `python3 writeup/sync_pack.py` would write), and every
                     `body = N words` / `our body is N words` figure quoted in KAGGLE_PACK.md
                     matches the real count.
  W3  SHA template   KAGGLE_PACK.md still carries a `<...SHA_40 ...>` template placeholder
                     and no 40-hex SHA was pasted as the first line of the §4 block (the SHA is
                     added at paste time on top of the final commit; a pasted stale SHA is a
                     submission bug).
  W4  claims_lint    `python3 tools/claims_lint.py <root>` exits 0 (skipped with --skip-claims-lint).

Usage: python3 tools/writeup_gate.py [--root DIR] [--skip-claims-lint]
Exit 0 = `VERDICT: PASS`; exit 1 = `VERDICT: FAIL`.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIMIT = 2000
BEGIN = "<!-- BEGIN DESCRIPTION -->"
END = "<!-- END DESCRIPTION -->"
HEX40 = re.compile(r"^[0-9a-f]{40}$")
QUOTED_BODY_WORDS = re.compile(r"(?:body = |our body is )(\d+) words")
SHA40_PLACEHOLDER = re.compile(r"<[A-Za-z0-9_]*SHA_40\b")


def split_writeup(text: str):
    """Return (title_line, desc_body) using the same boundary as writeup/sync_pack.py."""
    body = text.split("---\n\n<!--")[0].rstrip() + "\n"
    title, rest = body.split("\n", 1)
    return title, rest.lstrip("\n")


def word_counts(writeup_text: str) -> dict:
    """Whitespace-split word counts, in the three units the submission rules talk about.

    body_words      WRITEUP body including the H1 line (the number sync_pack.py prints)
    desc_words      Project Description body pasted into Kaggle (the H1 goes in the Title field)
    desc_words_sha  desc_words + the 40-char SHA line; if that line is already the first line of
                    desc it is already counted (no double count)
    """
    title, desc = split_writeup(writeup_text)
    body = title + "\n" + desc
    first = desc.split("\n", 1)[0].strip()
    has_sha_line = bool(HEX40.match(first))
    desc_words = len(desc.split())
    return {
        "body_words": len(body.split()),
        "desc_words": desc_words,
        "desc_words_sha": desc_words + (0 if has_sha_line else 1),
        "has_sha_line": has_sha_line,
    }


def pack_block(pack_text: str):
    """Return the raw §4 description block (between the BEGIN/END markers, markers excluded)."""
    a = pack_text.index(BEGIN) + len(BEGIN)
    b = pack_text.index(END)
    return pack_text[a:b]


def run_gate(root: Path, skip_claims_lint: bool = False) -> int:
    ok = True

    wpath = root / "writeup" / "WRITEUP.md"
    ppath = root / "writeup" / "KAGGLE_PACK.md"
    missing = [str(p.relative_to(root)) for p in (wpath, ppath) if not p.is_file()]
    if missing:
        print(f"VERDICT: FAIL  missing: {', '.join(missing)}")
        return 1

    wtext = wpath.read_text(encoding="utf-8")
    ptext = ppath.read_text(encoding="utf-8")

    # ---- W1: word budget --------------------------------------------------------------
    try:
        wc = word_counts(wtext)
        _, desc = split_writeup(wtext)
    except Exception as e:  # malformed WRITEUP.md (no H1 line etc.)
        print(f"W1  word budget   FAIL  cannot split WRITEUP.md: {e}")
        return 1
    w1_ok = wc["desc_words_sha"] <= LIMIT and wc["body_words"] <= LIMIT
    print(
        f"W1  word budget   {'OK' if w1_ok else 'FAIL'}  body(w/ H1)={wc['body_words']}  "
        f"desc={wc['desc_words']}  desc+SHA={wc['desc_words_sha']}  limit={LIMIT}"
        + ("  (SHA line already present in WRITEUP)" if wc["has_sha_line"] else "")
    )
    ok &= w1_ok

    # ---- W2: KAGGLE_PACK §4 sync ------------------------------------------------------
    try:
        block = pack_block(ptext)
    except ValueError:
        print("W2  pack sync     FAIL  KAGGLE_PACK.md is missing the BEGIN/END DESCRIPTION markers")
        return 1
    expected = "\n" + desc
    sync_ok = block == expected
    quoted = [int(x) for x in QUOTED_BODY_WORDS.findall(ptext)]
    quoted_ok = bool(quoted) and all(n == wc["body_words"] for n in quoted)
    w2_ok = sync_ok and quoted_ok
    detail = []
    if not sync_ok:
        # show the first differing line so the fix (run sync_pack.py) is obvious
        bl = block.splitlines()
        el = expected.splitlines()
        for i in range(max(len(bl), len(el))):
            a = bl[i] if i < len(bl) else "<missing>"
            b = el[i] if i < len(el) else "<missing>"
            if a != b:
                detail.append(f"first diff line {i + 1}: pack={a[:60]!r} vs writeup={b[:60]!r}")
                break
        detail.append("run: python3 writeup/sync_pack.py")
    if not quoted_ok:
        detail.append(f"quoted 'body = N words' {quoted} != real {wc['body_words']}")
    print(f"W2  pack sync     {'OK' if w2_ok else 'FAIL'}  §4 block {'==' if sync_ok else '!='} "
          f"WRITEUP body-H1; quoted counts {quoted or 'none'}" + ("  | " + "; ".join(detail) if detail else ""))
    ok &= w2_ok

    # ---- W3: SHA template --------------------------------------------------------------
    template_ok = SHA40_PLACEHOLDER.search(ptext) is not None
    first_pack_line = block.strip("\n").split("\n", 1)[0].strip()
    stale_sha = bool(HEX40.match(first_pack_line))
    w3_ok = template_ok and not stale_sha
    d3 = []
    if not template_ok:
        d3.append("template placeholder <...SHA_40 ...> missing from KAGGLE_PACK.md")
    if stale_sha:
        d3.append(f"a 40-hex SHA is already the first line of the §4 block: {first_pack_line}")
    print(f"W3  sha template  {'OK' if w3_ok else 'FAIL'}  marker={'present' if template_ok else 'MISSING'}; "
          f"§4 first line {'is a bare 40-hex SHA' if stale_sha else 'is not a bare SHA'}"
          + ("  | " + "; ".join(d3) if d3 else ""))
    ok &= w3_ok

    # ---- W4: claims_lint ---------------------------------------------------------------
    if skip_claims_lint:
        print("W4  claims_lint   SKIP  (--skip-claims-lint)")
    else:
        lint = root / "tools" / "claims_lint.py"
        if not lint.is_file():
            print("W4  claims_lint   FAIL  tools/claims_lint.py not found")
            ok = False
        else:
            r = subprocess.run([sys.executable, str(lint), str(root)], capture_output=True, text=True)
            tail = (r.stdout or "").strip().splitlines()
            tail_line = tail[-1] if tail else ""
            if r.returncode != 0 and r.stderr:
                tail_line = (tail_line + " | " + r.stderr.strip().splitlines()[-1])[:220]
            print(f"W4  claims_lint   {'OK' if r.returncode == 0 else 'FAIL'}  rc={r.returncode}"
                  + (f"  {tail_line[:160]}" if tail_line else ""))
            ok &= r.returncode == 0

    print(f"VERDICT: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Pre-submit gate for the Kaggle Writeup (word limit, pack sync, SHA template, claims_lint).")
    ap.add_argument("--root", default=str(ROOT), help="repo root holding writeup/ and tools/ (default: repo of this script)")
    ap.add_argument("--skip-claims-lint", action="store_true", help="do not run tools/claims_lint.py (unit fixtures)")
    args = ap.parse_args(argv)
    return run_gate(Path(args.root).resolve(), skip_claims_lint=args.skip_claims_lint)


if __name__ == "__main__":
    raise SystemExit(main())