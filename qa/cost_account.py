#!/usr/bin/env python3
"""Stage 2 cost ledger — per-task cost from artifacts/ (manifest.json + trajectory.json final_metrics).

QA 口径（2026-12-19，D-01 后；见 qa/STAGE2_COST_LEDGER.md）：
  cost(task) = prompt_tokens / 1e6 * IN_PRICE + completion_tokens / 1e6 * OUT_PRICE
  - tokens 取 `artifacts/<task>/trajectory.json` 的 `final_metrics`
    (`total_prompt_tokens`, `total_cached_tokens`, `total_completion_tokens`, `total_steps`)；
    `total_prompt_tokens` 已包含 cached（cached 是 prompt 的子集）。
  - 默认单价 = google-cloud/gemini-4-neon list price：$3 / M input，$15 / M output（WIN_PLAN 07:10Z）。
  - 默认 cached = 按全价计（保守上界，对齐 WIN_PLAN 的 "$3/$15 per M in/out" 口径）。
    `--cached-fraction 0.25` 可按「cached 输入打折到 25%」做敏感性（不是官方声明价，只作参考）。
  - reward 取 manifest.json 的 tasks[task].reward。

用法：
  python3 qa/cost_account.py <artifacts_dir> [--expect-tasks 29]
      [--in-price 3.0] [--out-price 15.0] [--cached-fraction 1.0]
      [--csv out.csv] [--json] [--quiet]

退出码：0 = 所有任务都有 final_metrics 且数量 == expect；1 = 有缺数/数量不符（仍打印已算部分）；2 = 参数/目录错。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import statistics
import sys

IN_PRICE = 3.0    # USD per 1M input tokens (gemini-4-neon list price)
OUT_PRICE = 15.0  # USD per 1M output tokens


def load(art_dir: str):
  man_path = os.path.join(art_dir, "manifest.json")
  if not os.path.isfile(man_path):
    raise SystemExit(f"no manifest.json under {art_dir}")
  man = json.load(open(man_path, encoding="utf-8"))
  tasks = man.get("tasks") or {}
  rows, missing = [], []
  for tid in sorted(tasks):
    tdir = os.path.join(art_dir, tid)
    tpath = os.path.join(tdir, "trajectory.json")
    fm = {}
    if os.path.isfile(tpath):
      try:
        fm = (json.load(open(tpath, encoding="utf-8")) or {}).get("final_metrics") or {}
      except Exception as exc:  # noqa: BLE001
        missing.append((tid, f"trajectory unreadable: {exc}"))
        fm = {}
    else:
      missing.append((tid, "trajectory.json missing"))
    p = fm.get("total_prompt_tokens")
    c = fm.get("total_cached_tokens")
    o = fm.get("total_completion_tokens")
    s = fm.get("total_steps")
    if p is None and o is None:
      missing.append((tid, "final_metrics has no token totals"))
    rows.append({
        "task": tid,
        "reward": float(tasks[tid].get("reward") or 0.0),
        "prompt": int(p or 0),
        "cached": int(c or 0),
        "completion": int(o or 0),
        "steps": int(s or 0),
    })
  return man, rows, missing


def cost_of(r, in_price, out_price, cached_fraction):
  cached = r["cached"] if cached_fraction is not None else 0
  uncached = max(r["prompt"] - r["cached"], 0)
  inp = (uncached * in_price + cached * in_price * (cached_fraction if cached_fraction is not None else 1.0)) / 1e6
  out = r["completion"] * out_price / 1e6
  return inp + out


def main(argv):
  ap = argparse.ArgumentParser(description="Stage 2 cost ledger from artifacts/ final_metrics")
  ap.add_argument("artifacts_dir")
  ap.add_argument("--expect-tasks", type=int, default=29)
  ap.add_argument("--in-price", type=float, default=IN_PRICE)
  ap.add_argument("--out-price", type=float, default=OUT_PRICE)
  ap.add_argument("--cached-fraction", type=float, default=1.0,
                  help="cached input billed at this fraction of in-price (default 1.0 = flat list price)")
  ap.add_argument("--csv", default="")
  ap.add_argument("--json", action="store_true")
  ap.add_argument("--quiet", action="store_true")
  a = ap.parse_args(argv[1:])

  man, rows, missing = load(a.artifacts_dir)
  for r in rows:
    r["cost"] = cost_of(r, a.in_price, a.out_price, a.cached_fraction)
    r["cost_per_reward"] = (r["cost"] / r["reward"]) if r["reward"] > 0 else None

  costs = [r["cost"] for r in rows]
  tot_cost = sum(costs)
  tot_prompt = sum(r["prompt"] for r in rows)
  tot_cached = sum(r["cached"] for r in rows)
  tot_compl = sum(r["completion"] for r in rows)
  tot_steps = sum(r["steps"] for r in rows)
  tot_reward = sum(r["reward"] for r in rows)
  n = len(rows)

  flat_cost = sum(cost_of(r, a.in_price, a.out_price, 1.0) for r in rows)
  discounted = sum(cost_of(r, a.in_price, a.out_price, a.cached_fraction) for r in rows)

  summary = {
      "artifacts_dir": os.path.abspath(a.artifacts_dir),
      "manifest_created": man.get("created"),
      "harness_model_api": (man.get("harness") or {}).get("model_api"),
      "harness_tree": (man.get("harness") or {}).get("tree"),
      "n_tasks": n,
      "expect_tasks": a.expect_tasks,
      "in_price_usd_per_m": a.in_price,
      "out_price_usd_per_m": a.out_price,
      "cached_fraction": a.cached_fraction,
      "totals": {
          "prompt": tot_prompt, "cached": tot_cached, "completion": tot_compl, "steps": tot_steps,
          "reward_sum": round(tot_reward, 6), "reward_mean": round(tot_reward / n, 6) if n else None,
      },
      "cost": {
          "total_usd": round(tot_cost, 2),
          "mean_per_task_usd": round(tot_cost / n, 2) if n else None,
          "median_per_task_usd": round(statistics.median(costs), 2) if costs else None,
          "min_usd": round(min(costs), 2) if costs else None,
          "max_usd": round(max(costs), 2) if costs else None,
          "input_usd": round(tot_prompt * a.in_price / 1e6 if a.cached_fraction == 1.0 else
                             (discounted - tot_compl * a.out_price / 1e6), 2),
          "output_usd": round(tot_compl * a.out_price / 1e6, 2),
          "flat_list_total_usd": round(flat_cost, 2),
          "flat_list_mean_per_task_usd": round(flat_cost / n, 2) if n else None,
          "cost_per_reward_point_usd": round(tot_cost / tot_reward, 2) if tot_reward > 0 else None,
          "spend_on_zero_reward_tasks_usd": round(sum(r["cost"] for r in rows if r["reward"] == 0), 2),
          "zero_reward_tasks": [r["task"] for r in rows if r["reward"] == 0],
      },
      "missing": missing,
  }

  if a.json:
    print(json.dumps({"summary": summary, "tasks": rows}, ensure_ascii=False, indent=1))
  else:
    if not a.quiet:
      print(f"== cost ledger: {summary['artifacts_dir']}")
      print(f"   manifest.created={summary['manifest_created']}  harness.model_api={summary['harness_model_api']}"
            f"  harness.tree={str(summary['harness_tree'])[:12]}")
      print(f"   price: in=${a.in_price}/M out=${a.out_price}/M cached_fraction={a.cached_fraction}"
            f"  tasks={n} (expect {a.expect_tasks})")
      print()
      print(f"{'task':<40}{'reward':>8}{'steps':>6}{'prompt':>12}{'cached':>12}{'compl':>9}{'cost $':>9}{'$/pt':>7}")
      for r in sorted(rows, key=lambda x: -x["cost"]):
        cpr = f"{r['cost_per_reward']:.1f}" if r["cost_per_reward"] is not None else "-"
        print(f"{r['task']:<40}{r['reward']:>8.4f}{r['steps']:>6}{r['prompt']:>12,}{r['cached']:>12,}"
              f"{r['completion']:>9,}{r['cost']:>9.2f}{cpr:>7}")
      print()
    print(f"TOTAL cost ${tot_cost:,.2f}  mean/task ${tot_cost / n:,.2f}  median ${statistics.median(costs):,.2f}"
          f"  min ${min(costs):,.2f}  max ${max(costs):,.2f}" if costs else "no tasks")
    print(f"  input ${summary['cost']['input_usd']:,.2f} + output ${summary['cost']['output_usd']:,.2f}"
          f"  | flat-list(cached=full) total ${flat_cost:,.2f} mean ${flat_cost / n:,.2f}" if n else "")
    print(f"  tokens: prompt {tot_prompt:,} (cached {tot_cached:,}, {100.0 * tot_cached / tot_prompt if tot_prompt else 0:.1f}%)"
          f" completion {tot_compl:,} steps {tot_steps:,}")
    if summary["cost"]["cost_per_reward_point_usd"]:
      print(f"  mean reward {summary['totals']['reward_mean']:.4f}  cost/reward-point ${summary['cost']['cost_per_reward_point_usd']:,.2f}")
    if summary["cost"]["zero_reward_tasks"]:
      print(f"  zero-reward spend ${summary['cost']['spend_on_zero_reward_tasks_usd']:,.2f}"
            f" on {len(summary['cost']['zero_reward_tasks'])} task(s): {', '.join(summary['cost']['zero_reward_tasks'])}")
    if missing:
      print("  MISSING/INVALID:")
      for tid, why in missing:
        print(f"    - {tid}: {why}")

  if a.csv:
    with open(a.csv, "w", newline="", encoding="utf-8") as f:
      w = csv.writer(f)
      w.writerow(["task", "reward", "steps", "prompt_tokens", "cached_tokens", "completion_tokens", "cost_usd"])
      for r in sorted(rows, key=lambda x: -x["cost"]):
        w.writerow([r["task"], f"{r['reward']:.6f}", r["steps"], r["prompt"], r["cached"], r["completion"],
                    f"{r['cost']:.4f}"])

  ok = (not missing) and (n == a.expect_tasks) and n > 0
  return 0 if ok else 1


if __name__ == "__main__":
  sys.exit(main(sys.argv))