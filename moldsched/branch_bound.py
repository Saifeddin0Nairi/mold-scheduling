"""Exact method: depth-first Branch and Bound.

Search space
    A node is a partial schedule built by serial generation: jobs are added
    one by one, each at the earliest time when its machine and its mold are
    both free. Branching = choose the next (job, machine) pair.

Why it is exact
    Take any optimal schedule and push every job as far left as possible.
    Each job then starts exactly when its machine predecessor finishes or when
    its mold becomes ready (or at 0). Listing the jobs by (start, machine)
    and re-building them with the serial rule gives that same schedule back,
    so exploring all such lists finds an optimum.

Reductions (they keep the method exact)
    * jobs are added in non-decreasing (start, machine) order, so every
      schedule is generated once only;
    * the very first job goes to machine 0 (the machines are identical);
    * among identical unscheduled jobs (same p, same mold) only one is tried.

Bound at each node (prune when LB >= best known makespan)
    max( current makespan,
         ceil((load machine 1 + load machine 2 + remaining work) / 2),
         for every mold k: ready time of k + remaining work of k ).
"""
from __future__ import annotations

import math
import time
from typing import Dict, List, Optional, Tuple

from .bounds import lower_bound
from .heuristics import greedy_lpt
from .instance import Instance, Job
from .schedule import Schedule


class _Timeout(Exception):
    pass


def branch_and_bound(instance: Instance, time_limit: Optional[float] = 60.0,
                     initial: Optional[Schedule] = None) -> Tuple[Optional[Schedule], int, bool]:
    """Return ``(best_schedule, best_makespan, proved_optimal)``.

    `initial` (e.g. the best heuristic schedule) gives the first upper bound;
    LPT is used if none is given. If the time limit is hit, the best schedule
    found so far is returned with ``proved_optimal = False``.
    """
    t0 = time.perf_counter()
    root_lb = lower_bound(instance)
    best = initial if initial is not None else greedy_lpt(instance)
    branch_and_bound.last_nodes = 0
    if best.makespan <= root_lb:
        return best, best.makespan, True

    M = instance.num_machines
    cd = {j.mold: instance.cooldown(j.mold) for j in instance.jobs}
    jobs = sorted(instance.jobs, key=lambda j: (-j.p, j.mold, j.id))   # LPT branching order
    rem_load: Dict[int, int] = {}
    for j in jobs:
        rem_load[j.mold] = rem_load.get(j.mold, 0) + j.p + cd[j.mold]
    for k in rem_load:
        rem_load[k] -= cd[k]                 # no cooldown after the last use

    state = {
        "best_val": best.makespan, "best_seq": None, "nodes": 0,
        "machine_time": [0] * M, "mold_free": {}, "rem_total": sum(j.p for j in jobs),
    }
    used = [False] * len(jobs)
    seq: List[Tuple[Job, int]] = []

    def node_lb(last_start: int) -> int:
        mt = state["machine_time"]
        lb = max(max(mt), math.ceil((sum(mt) + state["rem_total"]) / M))
        for k, load in rem_load.items():
            if load > 0:
                lb = max(lb, max(state["mold_free"].get(k, 0), last_start) + load)
        return lb

    def dfs(last_start: int, last_m: int, depth: int) -> None:
        state["nodes"] += 1
        if time_limit is not None and state["nodes"] % 512 == 0 and time.perf_counter() - t0 > time_limit:
            raise _Timeout
        if depth == len(jobs):
            val = max(state["machine_time"])
            if val < state["best_val"]:
                state["best_val"], state["best_seq"] = val, list(seq)
            return
        if node_lb(last_start) >= state["best_val"]:
            return
        mt, mold_free = state["machine_time"], state["mold_free"]
        children = []
        seen = set()
        for idx, job in enumerate(jobs):
            if used[idx] or (job.p, job.mold) in seen:
                continue
            seen.add((job.p, job.mold))
            ready = mold_free.get(job.mold, 0)
            machines = [0] if depth == 0 else range(M)
            for m in machines:
                start = max(mt[m], ready)
                if (start, m) <= (last_start, last_m):
                    continue            # keeps (start, machine) order -> no duplicates
                children.append((start + job.p, start, m, idx))
        children.sort()                 # earliest finishing child first
        for finish, start, m, idx in children:
            job = jobs[idx]
            old_mt, old_mf = mt[m], mold_free.get(job.mold)
            used[idx] = True
            mt[m] = finish
            mold_free[job.mold] = finish + cd[job.mold]
            rem_load[job.mold] -= job.p + (cd[job.mold] if rem_load[job.mold] > job.p else 0)
            state["rem_total"] -= job.p
            seq.append((job, m))
            dfs(start, m, depth + 1)
            seq.pop()
            state["rem_total"] += job.p
            rem_load[job.mold] += job.p + (cd[job.mold] if rem_load[job.mold] > 0 else 0)
            if old_mf is None:
                del mold_free[job.mold]
            else:
                mold_free[job.mold] = old_mf
            mt[m] = old_mt
            used[idx] = False
            if state["best_val"] <= root_lb:
                return                  # cannot do better than the root bound

    try:
        dfs(-1, -1, 0)
        optimal = True
    except _Timeout:
        optimal = False
    if state["best_seq"] is not None:
        best = Schedule.from_sequence(instance, state["best_seq"])
    optimal = optimal or best.makespan <= root_lb
    branch_and_bound.last_nodes = state["nodes"]
    return best, best.makespan, optimal
