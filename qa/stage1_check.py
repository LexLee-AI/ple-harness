#!/usr/bin/env python3
"""Stage 1 acceptance gate checker (QA, read-only).

Usage:
    python3 qa/stage1_check.py [repo_dir] [--json]

Checks the mechanical gates of the Kaggle Stage 1 Writeup requirements on a
candidate commit/worktree (default: this repo checkout):

  G0-1  Writeup word count <= 2000 in all three counting conventions
  G0-2  a real 40-hex commit SHA at the top of the writeup (not a placeholder)
  G0-3  submission.yaml declares one of the 11 google-cloud/<id> models
  G0-4  root has LICENSE (Apache-2.0 or MIT), serve.py or harness.py
  G0-5  unpacked artifacts/ present (<= 512 MiB, <= 10,000 files, no symlink)
  G0-6  tools/claims_lint.py exits 0 (stale-claim lint)
  R5-3  the 3 required figures are referenced and exist (architecture,
        score-vs-cost, failure breakdown on the 29 dev tasks) + 560x280 cover

It does NOT judge the rubric content (R1-R4: evidence, ablations, tables) —
that is the human/QA pass in qa/STAGE1_ACCEPTANCE.md. It prints tick lines
`ok|WARN|FAIL  <id>  <detail>` and exits 1 when any FAIL remains.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import struct
import subprocess
import sys

MODELS_11 = {
    "gemini-4-argon", "gemini-4-carbon", "gemini-4-neon", "gemini-4-hydrogen",
    "gemini-3.8-flash", "gemini-3.1-pro-preview", "claude-opus-5-5",
    "gpt-oss-120b", "glm-5.2", "gemma-4-26b", "llama-4-maverick",
}
HEX40 = re.compile(r"\b[0-9a-f]{40}\b")
IMG = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")


def png_dim(p: pathlib.Path):
    try:
        with open(p, "rb") as f:
            head = f.read(24)
        if head[:8] != b"\x89PNG\r\n\x1a\n":
            return None
        return struct.unpack(">II", head[16:24])
    except OSError:
        return None


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    root = pathlib.Path(a.repo).resolve()
    ticks = []  # (status, id, detail)

    def tick(status, cid, detail):
        ticks.append({"status": status, "id": cid, "detail": detail})

    def rel(*p):
        return root.joinpath(*p)

    wpath, ppath = rel("writeup", "WRITEUP.md"), rel("writeup", "KAGGLE_PACK.md")
    w = wpath.read_text(encoding="utf-8") if wpath.exists() else ""
    p = ppath.read_text(encoding="utf-8") if ppath.exists() else ""
    if not w:
        tick("FAIL", "G0-1", "writeup/WRITEUP.md missing")

    # --- G0-1 word counts -------------------------------------------------
    body = w.split("---\n\n<!--")[0].rstrip() + "\n" if w else ""
    wc_writeup = len(body.split())
    blk = ""
    if "<!-- BEGIN DESCRIPTION -->" in p and "<!-- END DESCRIPTION -->" in p:
        s = p.index("<!-- BEGIN DESCRIPTION -->") + len("<!-- BEGIN DESCRIPTION -->")
        e = p.index("<!-- END DESCRIPTION -->")
        blk = p[s:e].strip()
    wc_pack = len(blk.split())
    sha_top = ""
    for line in (blk or body).splitlines()[:12]:
        if HEX40.search(line) and not line.strip().startswith("<!--"):
            sha_top = HEX40.search(line).group(0)
            break
    wc_with_sha = wc_pack if sha_top else wc_pack + 1  # SHA line already in block, or pasted on top
    wc_max = max(wc_writeup, wc_pack, wc_with_sha)
    detail = (f"WRITEUP.md incl H1={wc_writeup}  KAGGLE_PACK block={wc_pack}  "
              f"+SHA line={wc_with_sha}")
    if wc_max > 2000:
        tick("FAIL", "G0-1", detail + f"  -> over by {wc_max - 2000}")
    elif wc_max > 1995:
        tick("WARN", "G0-1", detail + f"  ({2000 - wc_max} words of margin; target <=1995)")
    else:
        tick("ok", "G0-1", detail)

    # --- G0-2 40-hex SHA at top -----------------------------------------
    placeholders = re.findall(r"<[^>\n]*SHA[ _-]?40\b[^>\n]*>|\b[A-Z][A-Z0-9_]*SHA_40\b", p)
    w_hex = HEX40.findall(w)
    if sha_top and not placeholders:
        tick("ok", "G0-2", f"top-of-writeup SHA = {sha_top}")
    else:
        msg = f"top SHA={sha_top or 'NONE'}"
        if placeholders:
            msg += f"; placeholder left in KAGGLE_PACK x{len(placeholders)}"
        msg += f"; 40-hex tokens in WRITEUP.md={len(w_hex)}"
        tick("FAIL", "G0-2", msg)

    # --- G0-3 model_api ---------------------------------------------------
    sy = rel("submission.yaml")
    model_api = ""
    if sy.exists():
        m = re.search(r"^\s*model_api\s*:\s*[\"']?([^\"'\s#]+)", sy.read_text(encoding="utf-8"), re.M)
        model_api = m.group(1) if m else ""
    mid = model_api.split("/", 1)[1] if "/" in model_api else model_api
    if model_api.startswith("google-cloud/") and mid in MODELS_11:
        tick("ok", "G0-3", f"submission.yaml model_api={model_api}")
    else:
        tick("FAIL", "G0-3", f"model_api={model_api or 'MISSING'} (must be google-cloud/<one of 11>)")

    # --- G0-4 LICENSE + serve.py / harness.py ----------------------------
    lic = rel("LICENSE")
    ltxt = lic.read_text(encoding="utf-8", errors="ignore")[:4000] if lic.exists() else ""
    lic_ok = ("Apache License" in ltxt) or ("MIT License" in ltxt) or ("Permission is hereby granted, free of charge" in ltxt)
    entry = [f for f in ("serve.py", "harness.py") if rel(f).exists()]
    if lic_ok and entry:
        tick("ok", "G0-4", f"LICENSE ok; entry={entry}")
    else:
        tick("FAIL", "G0-4", f"LICENSE ok={lic_ok}; entry files={entry}")

    # --- G0-5 artifacts/ --------------------------------------------------
    ad = rel("artifacts")
    if not ad.is_dir():
        tick("FAIL", "G0-5", "artifacts/ missing at repo root")
    else:
        n, sz, sym = 0, 0, 0
        for d, _, fs in os.walk(ad):
            for f in fs:
                fp = pathlib.Path(d) / f
                n += 1
                if fp.is_symlink():
                    sym += 1
                else:
                    sz += fp.stat().st_size
        det = f"files={n} size={sz/1048576:.1f} MiB symlinks={sym}"
        bad = n > 10000 or sz > 512 * 1048576 or sym > 0 or n == 0
        tick("FAIL" if bad else "ok", "G0-5", det)

    # --- G0-6 claims_lint -------------------------------------------------
    cl = rel("tools", "claims_lint.py")
    if cl.exists():
        r = subprocess.run([sys.executable, str(cl)], cwd=str(root), capture_output=True, text=True)
        verdict = [l for l in r.stdout.splitlines() if "VERDICT" in l]
        warns = [l.strip()[:90] for l in r.stdout.splitlines() if l.strip().startswith("warn")]
        tick("ok" if r.returncode == 0 else "FAIL", "G0-6",
             f"rc={r.returncode} {(verdict[-1] if verdict else '').strip()}; warns={len(warns)}")
    else:
        tick("WARN", "G0-6", "tools/claims_lint.py not in this checkout")

    # --- R5-3 figures + cover --------------------------------------------
    imgs = IMG.findall(w)
    fig = []
    for alt, src in imgs:
        fp = (root / "writeup" / src) if not os.path.isabs(src) else pathlib.Path(src)
        if not fp.exists():
            fp = root / src
        dim = png_dim(fp) if fp.exists() else None
        fig.append({"alt": alt, "src": src, "exists": fp.exists(),
                    "dims": list(dim) if dim else None,
                    "bytes": fp.stat().st_size if fp.exists() else 0})
    need = {"architecture": False, "score_vs_cost": False, "failure": False}
    for f in fig:
        low = f["src"].lower()
        if "architecture" in low:
            need["architecture"] = True
        if "score_vs_cost" in low and "ablation" not in low:
            need["score_vs_cost"] = True
        if "failure" in low and "ablation" not in low:
            need["failure"] = True
    missing = [k for k, v in need.items() if not v]
    broken = [f["src"] for f in fig if not f["exists"]]
    if missing or broken:
        tick("FAIL", "R5-3", f"missing figures={missing} broken={broken}; imgs={[f['src'] for f in fig]}")
    else:
        tick("ok", "R5-3", f"{len(fig)} images: " + ", ".join(
            f"{os.path.basename(f['src'])}{f['dims'] or ''}" for f in fig))
    old_arch = [f["src"] for f in fig if "architecture_s2" in f["src"].lower()]
    if old_arch:
        tick("WARN", "R5-3a", f"architecture figure is still {old_arch} (s2/v3.8 line; v5 must draw the v4 layer)")
    cov = rel("writeup", "cover_560x280.png")
    cd = png_dim(cov) if cov.exists() else None
    tick("ok" if cd == (560, 280) else ("WARN" if not cov.exists() else "FAIL"), "R5-3b",
         f"cover dims={cd}")

    # --- output ------------------------------------------------------------
    if a.json:
        print(json.dumps({"repo": str(root), "ticks": ticks}, ensure_ascii=False, indent=1))
    else:
        for t in ticks:
            print(f"{t['status']:4s} {t['id']:7s} {t['detail']}")
        nf = sum(1 for t in ticks if t["status"] == "FAIL")
        print(f"VERDICT: {'PASS' if nf == 0 else 'FAIL'} ({nf} FAIL)")
    return 0 if all(t["status"] != "FAIL" for t in ticks) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))