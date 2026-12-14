"""Improvement methods: local search and simulated annealing.

Solution encoding: a permutation of the jobs (a priority list). It is decoded
with mold-aware list scheduling (``heuristics.list_scheduling``), so every
permutation gives a feasible schedule and the search never has to repair
anything.
"""
from __future__ import annotations

import math
import random
from typing import List, Optional

from .bounds import lower_bound
from .heuristics import list_scheduling
from .instance import Instance, Job
from .schedule import Schedule


def schedule_to_order(schedule: Schedule) -> List[Job]:
    """Priority list that reproduces a schedule: jobs sorted by start time."""
    return sorted(schedule.instance.jobs, key=lambda j: (schedule.job_start[j.id], schedule.job_machine[j.id]))


def _neighbor(order: List[Job], rng: random.Random) -> List[Job]:
    """Random swap (50 %) or random re-insertion (50 %) of a job."""
    new = list(order)
    i, k = rng.randrange(len(new)), rng.randrange(len(new))
    if rng.random() < 0.5:
        new[i], new[k] = new[k], new[i]
    else:
        new.insert(k, new.pop(i))
    return new


def local_search(instance: Instance, init: Schedule, max_rounds: int = 50) -> Schedule:
    """First-improvement descent with the *swap of two jobs* neighbourhood.
    Stops at a local optimum, after `max_rounds` passes, or at the lower bound."""
    lb = lower_bound(instance)
    order = schedule_to_order(init)
    best = list_scheduling(instance, order)
    if init.makespan < best.makespan:
        best = init
    n = len(order)
    for _ in range(max_rounds):
        improved = False
        for i in range(n - 1):
            for k in range(i + 1, n):
                if order[i].p == order[k].p and order[i].mold == order[k].mold:
                    continue                      # identical jobs: useless swap
                order[i], order[k] = order[k], order[i]
                s = list_scheduling(instance, order)
                if s.makespan < best.makespan:
                    best, improved = s, True
                    if best.makespan <= lb:
                        return best
                else:
                    order[i], order[k] = order[k], order[i]
        if not improved:
            break
    return best


def simulated_annealing(instance: Instance, init: Schedule, max_iter: int = 3000,
                        start_temp: float = 10.0, end_temp: float = 0.05,
                        seed: Optional[int] = None) -> Schedule:
    """Simulated annealing on the priority list.

    * neighbour: swap or re-insertion of a random job
    * acceptance: always if not worse, else with probability exp(-delta / T)
    * cooling: geometric, from `start_temp` to `end_temp` in `max_iter` steps
    * early stop as soon as the lower bound is reached (proved optimal).
    """
    rng = random.Random(seed)
    lb = lower_bound(instance)
    best = init
    if best.makespan <= lb or instance.n < 2:
        return best
    current = schedule_to_order(init)
    current_cost = list_scheduling(instance, current).makespan
    alpha = (end_temp / start_temp) ** (1.0 / max_iter)
    T = start_temp
    for _ in range(max_iter):
        cand = _neighbor(current, rng)
        s = list_scheduling(instance, cand)
        delta = s.makespan - current_cost
        if delta <= 0 or rng.random() < math.exp(-delta / T):
            current, current_cost = cand, s.makespan
            if s.makespan < best.makespan:
                best = s
                if best.makespan <= lb:
                    break
        T *= alpha
    return best
