"""Constructive heuristics (greedy and randomised greedy)."""
from __future__ import annotations

import random
from typing import Callable, Dict, List, Optional, Tuple

from .bounds import mold_loads
from .instance import Instance, Job
from .schedule import Schedule


def _earliest(job: Job, machine_time: List[int], mold_free: Dict[int, int]) -> Tuple[int, int]:
    """Best machine for `job` and the start time it would get there."""
    mold_ready = mold_free.get(job.mold, 0)
    best_m = min(range(len(machine_time)), key=lambda m: (max(machine_time[m], mold_ready), m))
    return max(machine_time[best_m], mold_ready), best_m


def list_scheduling(instance: Instance, order: List[Job]) -> Schedule:
    """Serial list scheduling: take the jobs in `order`, put each one on the
    machine where it can start (hence finish) earliest."""
    machine_time = [0] * instance.num_machines
    mold_free: Dict[int, int] = {}
    seq = []
    for job in order:
        start, m = _earliest(job, machine_time, mold_free)
        machine_time[m] = start + job.p
        mold_free[job.mold] = start + job.p + instance.cooldown(job.mold)
        seq.append((job, m))
    return Schedule.from_sequence(instance, seq)


def greedy_lpt(instance: Instance) -> Schedule:
    """LPT: Longest Processing Time first, mold-aware list scheduling."""
    return list_scheduling(instance, sorted(instance.jobs, key=lambda j: -j.p))


def greedy_mold_dispatch(instance: Instance,
                         pick: Optional[Callable[[List[Tuple]], Tuple]] = None) -> Schedule:
    """Non-delay dispatching rule built for the mold constraint.

    At each step consider every unscheduled job with the time it could start.
    Keep the jobs that can start the earliest, and among them prefer the job
    whose mold still has the most work left (critical mold first), then the
    longest job. Keeping the busiest mold running all the time is what drives
    the makespan towards the mold lower bound.
    """
    remaining_load = dict(mold_loads(instance))
    remaining = list(instance.jobs)
    machine_time = [0] * instance.num_machines
    mold_free: Dict[int, int] = {}
    seq = []
    while remaining:
        cands = []
        for job in remaining:
            start, m = _earliest(job, machine_time, mold_free)
            cands.append((start, -remaining_load[job.mold], -job.p, job.id, job, m))
        cands.sort(key=lambda c: c[:4])
        chosen = pick(cands) if pick else cands[0]
        start, _, _, _, job, m = chosen
        remaining.remove(job)
        remaining_load[job.mold] -= job.p + instance.cooldown(job.mold)
        machine_time[m] = start + job.p
        mold_free[job.mold] = start + job.p + instance.cooldown(job.mold)
        seq.append((job, m))
    return Schedule.from_sequence(instance, seq)


def randomized_greedy(instance: Instance, rcl_fraction: float = 0.3, iterations: int = 20,
                      seed: Optional[int] = None) -> Schedule:
    """GRASP-like randomised greedy.

    The dispatching rule above is run `iterations` times; each time a job is
    drawn at random from the Restricted Candidate List (the best
    `rcl_fraction` of the candidates). The best schedule is returned; the
    loop stops early when the lower bound is reached.
    """
    from .bounds import lower_bound
    rng = random.Random(seed)
    lb = lower_bound(instance)

    def pick(cands):
        size = max(1, int(len(cands) * rcl_fraction))
        return rng.choice(cands[:size])

    best = None
    for _ in range(max(1, iterations)):
        s = greedy_mold_dispatch(instance, pick)
        if best is None or s.makespan < best.makespan:
            best = s
            if best.makespan <= lb:
                break               # proved optimal, no need to continue
    return best
