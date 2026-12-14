"""Run every method on a benchmark file and write one CSV row per instance.

    python scripts/run_experiments.py data/instances_A.txt -o results/results_A.csv -t 10 -j 8
"""
import argparse
import csv
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from moldsched import Instance, solve  # noqa: E402
from moldsched.solver import METHODS  # noqa: E402

FIELDS = (["Instance", "N", "Molds", "Class", "Index", "LB", "RefP2"] + METHODS
          + [f"T_{m}" for m in METHODS] + ["UB", "Nodes", "Optimal", "Gap%"])


def _run(args):
    inst, ref, time_limit, seed = args
    r = solve(inst, time_limit=time_limit, seed=seed)
    assert r.pop("schedule").is_feasible()
    row = {"Instance": inst.name, "N": inst.n, "Molds": inst.num_molds, "Class": inst.cls,
           "Index": inst.index, "RefP2": ref, **r}
    return {k: (round(v, 5) if isinstance(v, float) else v) for k, v in row.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("-o", "--output", default="results/results_A.csv")
    ap.add_argument("-t", "--time-limit", type=float, default=10.0, help="B&B limit per instance (s)")
    ap.add_argument("-j", "--jobs", type=int, default=os.cpu_count(), help="parallel worker processes")
    ap.add_argument("--reference", default=None, help="optional file with the P2||Cmax reference values")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--first", type=int, default=0)
    a = ap.parse_args()

    instances = Instance.parse(a.input)
    if a.first:
        instances = instances[: a.first]
    refs = [""] * len(instances)
    if a.reference:
        refs = [int(l.split()[4]) for l in open(a.reference) if l.strip()][: len(instances)]

    t0 = time.time()
    os.makedirs(os.path.dirname(a.output) or ".", exist_ok=True)
    with open(a.output, "w", newline="", encoding="utf-8") as f, ProcessPoolExecutor(a.jobs) as pool:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        tasks = [(inst, ref, a.time_limit, a.seed) for inst, ref in zip(instances, refs)]
        for k, row in enumerate(pool.map(_run, tasks, chunksize=2), 1):
            w.writerow(row)
            f.flush()
            if k % 50 == 0 or k == len(tasks):
                print(f"[{k}/{len(tasks)}] {row['Instance']} optimal={row['Optimal']} "
                      f"elapsed={time.time() - t0:.0f}s", flush=True)
    print(f"Results written to {a.output}")


if __name__ == "__main__":
    main()
