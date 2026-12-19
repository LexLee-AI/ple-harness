#!/usr/bin/env python3
"""Generic dev-set failure-bucket pipeline (replaces hand-classified CSV).

Works on a downloaded `ple-logs-<run_id>` tree or on `ple/runs/...` output, and
finds every graded task under `**/jobs/<tag>/<task>/verifier/grade.json`.

    python3 analysis/failure_buckets.py RUN_DIR [RUN_DIR ...] \
        --out analysis/out [--md FILE] [--figure FILE] [--label NAME]

Per failed criterion it emits a class (a-f, same taxonomy as
analysis/dev_failure_analysis.md) plus the id of the rule that fired, so the
classification is auditable instead of hand-assigned.

Classes
  a  hard-number / input-selection error (wrong number or wrong input picked)
  b  missed planted conflict or missing-information gap
  c  missing required statement (procedural / clause / scope statement absent)
  d  wrong disposition or over-claimed conclusion
  e  verifier pushed a wrong fix / rewrite dropped a passing statement
     (needs the run log; supply analysis/overrides.csv -> run,task,index,class)
  f  judge noise (reason text contradicts its own pass/fail score)
"""
import argparse
import csv
import glob
import json
import os
import re

# ---------------------------------------------------------------- rule tables
NOISE_RE = re.compile(
    r"(criterion is met|this criterion is met|meets the criterion|"
    r"aligns with the criterion|fulfil?ling the spirit|satisfying the spirit|"
    r"directly states the criterion|which aligns with the criterion|"
    r"therefore the artifact (meets|satisfies))",
    re.I,
)
OMIT_RE = re.compile(
    r"(does not (state|mention|contain|address|discuss|note|record|provide|"
    r"include|specify|give|present|calculate|engage|identify|acknowledge)|"
    r"is not addressed|not addressed|absent|no information|nothing about|"
    r"does not appear|never (states|mentions|addresses|names)|"
    r"fails to (state|mention|address|note|identify)|omits|omitted|"
    r"\blacks\b|no statement|not (directly )?stated|not directly present|"
    r"does not explicitly|does not reference|does not confirm|not found|"
    r"does not provide|does not name|not (mentioned|addressed|stated)|"
    r"no mention|without (stating|mentioning|identifying))",
    re.I,
)
NUM_RE = re.compile(
    r"(\d+(\.\d+)?\s*(m|kg|k|°c|deg c|%|in|mm|ft|mpa|kpa|s|h|hr|min)\b|"
    r"not the required|instead of the required|differs|contradicts|"
    r"wrong (value|number|value of)|reports? \d|"
    r"not \d+(\.\d+)?\s*(min|m|mm|ft|in|k|%|c)|rather than \d)",
    re.I,
)
CONFLICT_RE = re.compile(
    r"(conflict|contradict|differ|not recorded|neither|routed|shortfall|"
    r"inconsistent|discrepan|does not record|lacks|missing from|liquid limit|"
    r"plasticity|two founding elevations|revision block|hold.point|"
    r"information gap|gap in the record|transmittal)",
    re.I,
)
PROC_RE = re.compile(
    r"(memo|sow|standard|specification|record(ed)? in|document(ed)?|"
    r"transmittal|register|procedure|permit|form|submittal|report|"
    r"clause|article|shall|requires that)",
    re.I,
)
DISP_RE = re.compile(
    r"(disposition|verified|approv|reject|withheld|held|hold\b|open\b|"
    r"close|closed|closure|delay|escalat|ruling|sign.off|satisfactory)",
    re.I,
)


def classify(criterion: str, reason: str, has_deliverable: bool) -> tuple[str, str]:
    """Return (class, rule_id) for one failed criterion."""
    ct, rs = criterion or "", reason or ""
    if NOISE_RE.search(rs):
        return "f", "f1-reason-says-met"
    if not has_deliverable:
        return "e", "e0-no-deliverable-captured"
    omission = bool(OMIT_RE.search(rs))
    numeric = bool(NUM_RE.search(rs))
    conflict = bool(CONFLICT_RE.search(ct))
    disposition = bool(DISP_RE.search(ct))
    procedural = bool(PROC_RE.search(ct))
    if omission and conflict:
        return "b", "b1-conflict-unnamed-omission"
    if omission and procedural:
        return "c", "c1-procedural-statement-absent"
    if numeric and not omission:
        return "a", "a1-numeric-mismatch"
    if disposition and not omission:
        return "d", "d1-disposition-contradicted"
    if omission:
        return "c", "c2-statement-absent-generic"
    contrary = re.search(r"(criterion requires|criterion's requirement|criteria require|"
                         r"opposing the requirement|failing to state|criterion requires stating)", rs, re.I)
    if contrary:
        return "d", "d3-contrary-claim"
    if conflict:
        return "b", "b2-conflict-generic"
    if disposition:
        return "d", "d2-disposition-generic"
    if procedural:
        return "c", "c3-procedural-generic"
    if numeric:
        return "a", "a2-numeric-generic"
    return "c", "c9-unclassified"


# ---------------------------------------------------------------- discovery
def find_grades(root: str):
    """Yield (run_name, split, task, task_dir, grade_path)."""
    for gp in glob.glob(os.path.join(root, "**", "verifier", "grade.json"), recursive=True):
        task_dir = os.path.dirname(os.path.dirname(gp))
        parts = task_dir.split(os.sep)
        try:
            jobs_i = parts.index("jobs")
            split, raw = parts[jobs_i + 1], parts[jobs_i + 2]
        except (ValueError, IndexError):
            split, raw = "?", os.path.basename(task_dir)
        task = raw.split("__")[0]
        run_name = os.path.basename(task_dir)
        for i, p in enumerate(parts):
            if p.startswith("attempt") and i >= 1:
                run_name = parts[i - 1]
                break
        yield run_name, split, task, task_dir, gp


def criteria_text(vdir: str) -> dict[int, str]:
    txt = {}
    for f in glob.glob(os.path.join(vdir, "*.json")):
        b = os.path.basename(f)
        if b in ("grade.json", "reward.json"):
            continue
        try:
            d = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        if isinstance(d, dict) and isinstance(d.get("rubrics"), list):
            for i, r in enumerate(d["rubrics"]):
                txt[i] = str(r.get("name", "")).strip()
        elif isinstance(d, dict) and isinstance(d.get("verifiers"), list):
            for i, r in enumerate(d["verifiers"]):
                try:
                    txt[i] = str(r["config_input"]["criteria"]).strip()
                except Exception:
                    pass
        if txt:
            break
    return txt


def deliverable_stats(task_dir: str) -> tuple[int, float]:
    n, size = 0, 0.0
    files_dir = os.path.join(task_dir, "deliverables", "files")
    for dp, _, fns in os.walk(files_dir):
        for fn in fns:
            n += 1
            try:
                size += os.path.getsize(os.path.join(dp, fn))
            except OSError:
                pass
    if n == 0:
        # regrade attempts keep the captured submission under verifier/ instead of deliverables/
        for sub in (os.path.join("verifier", "submission"), os.path.join("verifier", "candidate")):
            for dp, _, fns in os.walk(os.path.join(task_dir, sub)):
                n += len(fns)
            if n:
                break
    cap = os.path.join(task_dir, "deliverables", "capture.json")
    if n == 0 and os.path.exists(cap):
        try:
            d = json.load(open(cap, encoding="utf-8"))
            files = d.get("files") or []
            n = len(files)
            size = sum(float(f.get("size", 0) or 0) for f in files)
        except Exception:
            pass
    return n, size


def load_overrides(path: str) -> dict:
    out = {}
    if path and os.path.exists(path):
        for r in csv.DictReader(open(path, encoding="utf-8")):
            out[(r["run"], r["task"], str(r["index"]))] = r["class"].strip()
    return out


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--out", default="analysis/out")
    ap.add_argument("--md", default="")
    ap.add_argument("--figure", default="")
    ap.add_argument("--label", default="")
    ap.add_argument("--overrides", default="analysis/overrides.csv")
    ap.add_argument("--first-wins", action="store_true",
                    help="when a task is graded in several of the given trees, keep only "
                         "the first root that has it (order of the positional arguments)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    overrides = load_overrides(a.overrides)

    rows, per_task, seen_tasks = [], [], set()
    for root in a.runs:
        for run_name, split, task, task_dir, gp in sorted(find_grades(root)):
            if a.first_wins and task in seen_tasks:
                print(f"skip duplicate task {task} under {root}")
                continue
            seen_tasks.add(task)
            try:
                g = json.load(open(gp, encoding="utf-8"))
            except Exception as e:
                print(f"skip {gp}: {e}")
                continue
            crit = criteria_text(os.path.dirname(gp))
            dfiles, dsize = deliverable_stats(task_dir)
            grades = g.get("grades") or []
            lbl = a.label or run_name
            w_tot = sum(float(x.get("weight", 0)) for x in grades)
            w_pass = sum(float(x.get("weight", 0)) for x in grades if x.get("passed"))
            by_class = {}
            for x in grades:
                if x.get("passed"):
                    continue
                i = x.get("index", -1)
                ov = overrides.get((run_name, task, str(i)))
                cls, rule = classify(crit.get(i, ""), str(x.get("reason", "")), dfiles > 0)
                if ov:
                    cls, rule = ov, "ov-manual"
                by_class[cls] = by_class.get(cls, 0.0) + float(x.get("weight", 0))
                rows.append(dict(
                    run=lbl, split=split, task=task, index=i,
                    weight=x.get("weight"), passed=0, category=cls, rule=rule,
                    criterion=(crit.get(i, "") or "")[:400],
                    reason_excerpt=str(x.get("reason", "")).replace("\n", " ")[:400],
                ))
            per_task.append(dict(
                run=lbl, split=split, task=task,
                score=round(float(g.get("score", 0)), 6),
                criteria=len(grades),
                n_pass=sum(1 for x in grades if x.get("passed")),
                w_pass=round(w_pass, 3), w_total=round(w_tot, 3),
                w_fail=round(sum(by_class.values()), 3),
                by_class={k: round(v, 3) for k, v in sorted(by_class.items())},
                deliverable_files=dfiles, deliverable_mib=round(dsize / 2**20, 3),
                judge=g.get("judge_model"),
            ))

    if not rows and not per_task:
        raise SystemExit("no graded tasks found under: " + ", ".join(a.runs))

    with open(os.path.join(a.out, "failure_buckets.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["run", "split", "task", "index", "weight",
                                          "passed", "category", "rule", "criterion",
                                          "reason_excerpt"])
        w.writeheader()
        w.writerows(rows)

    agg = {}
    for t in per_task:
        for k, v in t["by_class"].items():
            agg[k] = agg.get(k, 0.0) + v
    summary = dict(
        runs=sorted({t["run"] for t in per_task}),
        tasks=per_task,
        class_weight={k: round(v, 3) for k, v in sorted(agg.items())},
        class_share={k: round(v / max(sum(agg.values()), 1e-9), 4) for k, v in agg.items()},
        totals=dict(
            tasks=len(per_task),
            criteria=sum(t["criteria"] for t in per_task),
            w_pass=round(sum(t["w_pass"] for t in per_task), 3),
            w_total=round(sum(t["w_total"] for t in per_task), 3),
            mean_score=round(sum(t["score"] for t in per_task) / max(len(per_task), 1), 6),
            zero_deliverable=sum(1 for t in per_task if t["deliverable_files"] == 0),
        ),
    )
    json.dump(summary, open(os.path.join(a.out, "failure_buckets_summary.json"), "w"),
              indent=1, ensure_ascii=False)

    if a.md:
        write_md(a.md, summary)
    if a.figure:
        write_figure(a.figure, per_task)
    print(json.dumps(summary["totals"], ensure_ascii=False))
    print("class_share:", json.dumps(summary["class_share"], ensure_ascii=False))


NAMES = dict(a="a hard-number/input", b="b unnamed record conflict/gap",
             c="c missing required statement", d="d wrong disposition",
             e="e verifier-induced/uncaptured", f="f judge noise")


def write_md(path: str, s: dict):
    L = ["# Dev-set failure buckets (auto-classified)", "",
         "Source runs: " + ", ".join(s["runs"]), "",
         "| task | score | criteria | w_pass/w_total | delivered files | dominant class |",
         "|---|---:|---:|---:|---:|---|"]
    for t in sorted(s["tasks"], key=lambda x: (x["task"], x["run"])):
        dom = max(t["by_class"].items(), key=lambda kv: kv[1])[0] if t["by_class"] else "-"
        L.append(f"| {t['task']} ({t['run']}) | {t['score']:.3f} | {t['n_pass']}/{t['criteria']} | "
                 f"{t['w_pass']:.0f}/{t['w_total']:.0f} | {t['deliverable_files']} | {dom} |")
    L += ["", "## Failed weight by class", "", "| class | failed weight | share |", "|---|---:|---:|"]
    for k, v in s["class_weight"].items():
        L.append(f"| {NAMES.get(k, k)} | {v:.0f} | {s['class_share'].get(k, 0)*100:.1f}% |")
    L += ["", f"Totals: {s['totals']}"]
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")


def write_figure(path: str, per_task: list):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    classes = ["a", "b", "c", "d", "e", "f"]
    colors = dict(a="#c0392b", b="#e67e22", c="#f1c40f", d="#2980b9", e="#8e44ad", f="#95a5a6")
    tasks = [f"{t['task'][:26]}·{t['run']}" for t in per_task]
    fig, ax = plt.subplots(figsize=(11, max(4.2, 0.32 * len(tasks) + 1.4)))
    left = [0.0] * len(tasks)
    for c in classes:
        vals = [t["by_class"].get(c, 0.0) for t in per_task]
        if any(vals):
            ax.barh(tasks, vals, left=left, color=colors[c], label=NAMES[c], height=0.72)
            left = [l + v for l, v in zip(left, vals)]
    for i, t in enumerate(per_task):
        ax.text(left[i] + 1.5, i, f"{t['score']:.3f}", va="center", fontsize=7, color="#333")
    ax.set_xlabel("failed rubric weight (points)")
    ax.set_title("Dev-set failure buckets: where the rubric weight is lost")
    ax.legend(fontsize=7, ncol=3, loc="lower right", frameon=False)
    ax.invert_yaxis()
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    print("figure ->", path)


if __name__ == "__main__":
    main()