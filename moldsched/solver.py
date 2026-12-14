"""Pipeline used by the CLI and the experiments: bound -> heuristics -> SA -> B&B."""
from __future__ import annotations

import time
from typing import Dict

from .bounds import lower_bound
from .branch_bound import branch_and_bound
from .heuristics import greedy_lpt, greedy_mold_dispatch, randomized_greedy
from .instance import Instance
from .metaheuristics import simulated_annealing

METHODS = ["LPT", "Dispatch", "GRASP", "SA", "BnB"]


def solve(instance: Instance, time_limit: float = 10.0, seed: int = 42, sa_iter: int = 3000) -> Dict:
    """Run every method on one instance. Returns a dict of results and the
    best schedule under key "schedule"."""
    r: Dict = {"LB": lower_bound(instance)}
    sched = {}

    def timed(name, fn):
        t = time.perf_counter()
        s = fn()
        r[name], r[f"T_{name}"] = s.makespan, time.perf_counter() - t
        sched[name] = s
        return s

    timed("LPT", lambda: greedy_lpt(instance))
    timed("Dispatch", lambda: greedy_mold_dispatch(instance))
    timed("GRASP", lambda: randomized_greedy(instance, seed=seed))
    start = min(sched.values(), key=lambda s: s.makespan)
    timed("SA", lambda: simulated_annealing(instance, start, max_iter=sa_iter, seed=seed))

    t = time.perf_counter()
    best_heur = min(sched.values(), key=lambda s: s.makespan)
    bb, val, optimal = branch_and_bound(instance, time_limit=time_limit, initial=best_heur)
    r["BnB"], r["T_BnB"], r["Optimal"] = val, time.perf_counter() - t, optimal
    r["Nodes"] = getattr(branch_and_bound, "last_nodes", 0)
    r["UB"] = val
    r["Gap%"] = 100.0 * (val - r["LB"]) / r["LB"] if r["LB"] else 0.0
    r["schedule"] = bb
    return r
