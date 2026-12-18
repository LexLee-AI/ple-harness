#!/usr/bin/env python3
"""Re-copy the WRITEUP.md body into KAGGLE_PACK.md (§4) and refresh its word count.

Usage (from anywhere):  python3 assist/writeup_v35/sync_pack.py
The block between <!-- BEGIN DESCRIPTION --> and <!-- END DESCRIPTION --> is replaced by
WRITEUP.md's body without its H1 title (which goes in the Kaggle Title field) and without
the trailing HTML comment.  Also rewrites the two "body = N words" mentions.
"""
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
w = open(os.path.join(HERE, "WRITEUP.md"), encoding="utf-8").read()
body = w.split("---\n\n<!--")[0].rstrip() + "\n"
wc = len(body.split())
title, rest = body.split("\n", 1)
assert title.startswith("# ")
new_body = rest.lstrip("\n")

p = open(os.path.join(HERE, "KAGGLE_PACK.md"), encoding="utf-8").read()
a = p.index("<!-- BEGIN DESCRIPTION -->") + len("<!-- BEGIN DESCRIPTION -->")
b = p.index("<!-- END DESCRIPTION -->")
p = p[:a] + "\n" + new_body + p[b:]
p = re.sub(r"body = \d+ words", f"body = {wc} words", p)
p = re.sub(r"our body is \d+ words", f"our body is {wc} words", p)
open(os.path.join(HERE, "KAGGLE_PACK.md"), "w", encoding="utf-8").write(p)
print(f"KAGGLE_PACK.md synced: body = {wc} words (limit 2000)")
