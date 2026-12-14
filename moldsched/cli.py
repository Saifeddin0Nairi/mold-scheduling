"""Command line: solve the instances of a file and print / draw the result.

Examples
    python -m moldsched data/instances_A.txt --index 1 --gantt gantt.png
    python -m moldsched data/instances_A.txt --first 10 --time-limit 5
    python -m moldsched --random 30 5 3 --gantt random.png
"""
from __future__ import annotations

import argparse

from .generator import random_instance
from .instance import Instance
from .solver import METHODS, solve


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="moldsched", description="2-machine scheduling with mold constraints (P2|mold|Cmax)")
    ap.add_argument("file", nargs="?", help="instance file (A or B format)")
    ap.add_argument("--index", type=int, help="solve only the k-th instance of the file (1-based)")
    ap.add_argument("--first", type=int, default=0, help="solve only the first K instances")
    ap.add_argument("--random", nargs=3, type=int, metavar=("N", "MOLDS", "CLASS"),
                    help="generate and solve one random instance instead of reading a file")
    ap.add_argument("--cooldown", type=int, default=0, help="max mold unavailability for --random (instances B)")
    ap.add_argument("-t", "--time-limit", type=float, default=10.0, help="Branch and Bound time limit (s)")
    ap.add_argument("-s", "--seed", type=int, default=42)
    ap.add_argument("--gantt", help="save the Gantt chart of the best schedule to this PNG (one instance only)")
    a = ap.parse_args(argv)

    if a.random:
        instances = [random_instance(*a.random, cooldown_max=a.cooldown, seed=a.seed)]
    elif a.file:
        instances = Instance.parse(a.file)
        if a.index:
            instances = [instances[a.index - 1]]
        elif a.first:
            instances = instances[: a.first]
    else:
        ap.error("give an instance file or --random N MOLDS CLASS")

    print(f"{'instance':<18}{'LB':>6}" + "".join(f"{m:>10}" for m in METHODS) + "   status")
    for inst in instances:
        r = solve(inst, time_limit=a.time_limit, seed=a.seed)
        assert r["schedule"].is_feasible(), "infeasible schedule"
        status = "optimal" if r["Optimal"] else f"gap {r['Gap%']:.2f}%"
        print(f"{inst.name:<18}{r['LB']:>6}" + "".join(f"{r[m]:>10}" for m in METHODS) + f"   {status}")
        if a.gantt and len(instances) == 1:
            from .visualization import plot_gantt
            plot_gantt(r["schedule"], save_path=a.gantt)
            print(f"Gantt chart saved to {a.gantt}")


if __name__ == "__main__":
    main()
